"""Database connection helpers and password-safe logging utilities."""

from __future__ import annotations

import logging
import os
import re
import sqlite3
import threading
from contextlib import contextmanager
from typing import Any, Generator

try:
    import pyodbc  # type: ignore
except ImportError:  # pragma: no cover
    pyodbc = None  # type: ignore

logger = logging.getLogger(__name__)

_PASSWORD_PATTERN = re.compile(r"(PWD|Password|pwd)=([^;]+)", re.IGNORECASE)
_MONGO_URI_PWD_PATTERN = re.compile(r"(mongodb(?:\+srv)?://[^:]+:)([^@]+)(@)", re.IGNORECASE)


def redact_connection_string(conn_str: str) -> str:
    """Mask passwords in ODBC connection strings and MongoDB URIs before logging."""
    masked = _PASSWORD_PATTERN.sub(r"\1=***REDACTED***", conn_str)
    masked = _MONGO_URI_PWD_PATTERN.sub(r"\1***REDACTED***\3", masked)
    return masked


class LocalSqliteOdbcCursor:
    """
    Lightweight adapter over sqlite3.Cursor supporting `?` parameterised
    queries and `{CALL usp_...}` emulation for offline verification when
    SQL Server is unavailable.
    """

    def __init__(self, conn: LocalSqliteOdbcConnection) -> None:
        self._conn = conn
        self._cursor = conn._sqlite.cursor()
        self.rowcount: int = 0

    def execute(self, sql: str, params: tuple[Any, ...] | list[Any] = ()) -> LocalSqliteOdbcCursor:
        stripped = sql.strip()
        if stripped.upper().startswith("{CALL"):
            return self._handle_stored_proc(stripped, params)
        self._cursor.execute(sql, params)
        self.rowcount = self._cursor.rowcount
        return self

    def _handle_stored_proc(self, call_sql: str, params: tuple[Any, ...] | list[Any]) -> LocalSqliteOdbcCursor:
        upper = call_sql.upper()
        if "USP_PLACEORDER" in upper:
            customer_id, product_id, quantity = params[0], params[1], params[2]
            row = self._cursor.execute(
                "SELECT stock_qty, unit_price FROM Inventory WHERE product_id = ?",
                (product_id,),
            ).fetchone()
            if row is None:
                raise RuntimeError("SQLSTATE 42000: Product not found.")
            stock_qty, unit_price = row
            if stock_qty < quantity:
                raise RuntimeError(
                    f"SQLSTATE 42000: Insufficient stock (available={stock_qty}, requested={quantity})."
                )
            self._cursor.execute(
                "UPDATE Inventory SET stock_qty = stock_qty - ? WHERE product_id = ?",
                (quantity, product_id),
            )
            self._cursor.execute(
                "INSERT INTO Orders (customer_id, product_id, quantity, total_amount, status) "
                "VALUES (?, ?, ?, ?, 'CONFIRMED')",
                (customer_id, product_id, quantity, unit_price * quantity),
            )
            self.rowcount = 1
            return self

        if "USP_TRANSFERFUNDS" in upper:
            from_acc, to_acc, amount = params[0], params[1], params[2]
            if amount <= 0:
                self._conn.last_proc_output = ("FAILED: Transfer amount must be positive",)
                return self
            src = self._cursor.execute(
                "SELECT balance FROM BankAccounts WHERE account_id = ?", (from_acc,)
            ).fetchone()
            if src is None:
                self._conn.last_proc_output = ("FAILED: Source account not found",)
                return self
            if src[0] < amount:
                self._conn.last_proc_output = ("FAILED: Insufficient funds",)
                return self
            dst = self._cursor.execute(
                "SELECT balance FROM BankAccounts WHERE account_id = ?", (to_acc,)
            ).fetchone()
            if dst is None:
                self._conn.last_proc_output = ("FAILED: Destination account not found",)
                return self
            self._cursor.execute(
                "UPDATE BankAccounts SET balance = balance - ? WHERE account_id = ?",
                (amount, from_acc),
            )
            self._cursor.execute(
                "UPDATE BankAccounts SET balance = balance + ? WHERE account_id = ?",
                (amount, to_acc),
            )
            self._cursor.execute(
                "INSERT INTO TransferLedger (from_account, to_account, amount, status) "
                "VALUES (?, ?, ?, 'COMPLETED')",
                (from_acc, to_acc, amount),
            )
            self._conn.last_proc_output = ("SUCCESS",)
            return self

        raise NotImplementedError(f"Unknown stored procedure: {call_sql}")

    def fetchone(self) -> tuple[Any, ...] | None:
        return self._cursor.fetchone()

    def fetchmany(self, size: int = 10) -> list[tuple[Any, ...]]:
        return self._cursor.fetchmany(size)

    def fetchall(self) -> list[tuple[Any, ...]]:
        return self._cursor.fetchall()

    def close(self) -> None:
        self._cursor.close()


class LocalSqliteOdbcConnection:
    """Thread-safe local sqlite3 wrapper mimicking pyodbc.Connection."""

    def __init__(self, db_path: str) -> None:
        self._sqlite = sqlite3.connect(db_path, check_same_thread=True, timeout=10.0)
        self._sqlite.execute("PRAGMA journal_mode=WAL;")
        self.autocommit = False
        self.last_proc_output: tuple[Any, ...] = ()

    def cursor(self) -> LocalSqliteOdbcCursor:
        return LocalSqliteOdbcCursor(self)

    def commit(self) -> None:
        self._sqlite.commit()

    def rollback(self) -> None:
        self._sqlite.rollback()

    def close(self) -> None:
        self._sqlite.close()


def init_local_sqlite_schema(db_path: str) -> None:
    """Create tables and views in local SQLite for offline demonstration."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS Inventory (
            product_id   INTEGER PRIMARY KEY,
            product_name TEXT NOT NULL,
            unit_price   REAL NOT NULL,
            stock_qty    INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS Orders (
            order_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id  INTEGER NOT NULL,
            product_id   INTEGER NOT NULL,
            quantity     INTEGER NOT NULL,
            total_amount REAL NOT NULL,
            status       TEXT NOT NULL DEFAULT 'PENDING',
            created_at   TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE VIEW IF NOT EXISTS vw_order_summary AS
        SELECT o.order_id, o.customer_id, i.product_name, o.quantity, o.total_amount, o.status
        FROM Orders o
        JOIN Inventory i ON o.product_id = i.product_id;

        CREATE TABLE IF NOT EXISTS BankAccounts (
            account_id   INTEGER PRIMARY KEY,
            holder_name  TEXT NOT NULL,
            balance      REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS TransferLedger (
            transfer_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            from_account INTEGER NOT NULL,
            to_account   INTEGER NOT NULL,
            amount       REAL NOT NULL,
            status       TEXT NOT NULL,
            created_at   TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS Learners (
            learner_id   INTEGER PRIMARY KEY,
            full_name    TEXT NOT NULL,
            email        TEXT NOT NULL UNIQUE
        );
        CREATE TABLE IF NOT EXISTS Enrolments (
            enrolment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            learner_id   INTEGER NOT NULL,
            course_code  TEXT NOT NULL,
            progress_pct REAL NOT NULL,
            status       TEXT NOT NULL
        );
        CREATE VIEW IF NOT EXISTS vw_learner_progress AS
        SELECT l.learner_id, l.full_name, e.course_code, e.progress_pct, e.status
        FROM Learners l
        JOIN Enrolments e ON l.learner_id = e.learner_id;
        """
    )
    conn.commit()
    conn.close()


DEFAULT_ODBC_CONN_STR = (
    "DRIVER={ODBC Driver 18 for SQL Server};"
    "SERVER=localhost;DATABASE=AssignmentDB;UID=sa;PWD=StrongPassword!123;"
    "TrustServerCertificate=yes;"
)


@contextmanager
def get_db_connection(
    conn_str: str | None = None,
    local_sqlite_path: str | None = None,
    autocommit: bool = False,
) -> Generator[Any, None, None]:
    """
    Context manager yielding a dedicated per-call / per-thread database connection.
    Uses pyodbc when USE_LIVE_DB=1 is set, otherwise uses LocalSqliteOdbcConnection.
    """
    use_live = os.getenv("USE_LIVE_DB", "0") == "1"
    effective_conn_str = conn_str or os.getenv("ODBC_CONN_STR", DEFAULT_ODBC_CONN_STR)

    if use_live:
        if pyodbc is None:
            raise ImportError("pyodbc is required when USE_LIVE_DB=1")
        logger.debug("Opening pyodbc connection: %s", redact_connection_string(effective_conn_str))
        conn = pyodbc.connect(effective_conn_str, autocommit=autocommit, timeout=10)
    else:
        db_path = local_sqlite_path or os.path.join(os.path.dirname(__file__), "..", "day17_local.db")
        conn = LocalSqliteOdbcConnection(os.path.abspath(db_path))
        conn.autocommit = autocommit

    try:
        yield conn
    except Exception:
        if not autocommit:
            conn.rollback()
        raise
    finally:
        conn.close()


def get_thread_id() -> int:
    """Return the current OS/Python thread identifier."""
    return threading.get_ident()
