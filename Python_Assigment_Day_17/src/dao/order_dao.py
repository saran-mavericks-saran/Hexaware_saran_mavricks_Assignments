"""Set 1: Order Service Persistence Layer using parameterised pyodbc queries."""

from __future__ import annotations

import os
from typing import Any

from src.db_connection import get_db_connection


class OrderDAO:
    """Data Access Object for dbo.Orders and dbo.vw_order_summary."""

    def __init__(self, conn_str: str | None = None, local_sqlite_path: str | None = None) -> None:
        self.conn_str = conn_str
        self.local_sqlite_path = local_sqlite_path

    def create(self, customer_id: int, product_id: int, quantity: int, total_amount: float, status: str = "PENDING") -> int:
        """Insert an order using parameterised query and return the new order_id."""
        with get_db_connection(self.conn_str, self.local_sqlite_path) as conn:
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO Orders (customer_id, product_id, quantity, total_amount, status) "
                "VALUES (?, ?, ?, ?, ?)",
                (customer_id, product_id, quantity, total_amount, status),
            )
            if os.getenv("USE_LIVE_DB", "0") == "1":
                cur.execute("SELECT CAST(SCOPE_IDENTITY() AS INT)")
                new_id = int(cur.fetchone()[0])
            else:
                new_id = int(cur._cursor.lastrowid)
            conn.commit()
            return new_id

    def get_by_id(self, order_id: int) -> tuple[Any, ...] | None:
        """Fetch a single order by primary key."""
        with get_db_connection(self.conn_str, self.local_sqlite_path) as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT order_id, customer_id, product_id, quantity, total_amount, status "
                "FROM Orders WHERE order_id = ?",
                (order_id,),
            )
            return cur.fetchone()

    def update_status(self, order_id: int, new_status: str) -> int:
        """Update order status and return affected row count."""
        with get_db_connection(self.conn_str, self.local_sqlite_path) as conn:
            cur = conn.cursor()
            cur.execute(
                "UPDATE Orders SET status = ? WHERE order_id = ?",
                (new_status, order_id),
            )
            conn.commit()
            return cur.rowcount

    def delete(self, order_id: int) -> int:
        """Delete an order by ID and return affected row count."""
        with get_db_connection(self.conn_str, self.local_sqlite_path) as conn:
            cur = conn.cursor()
            cur.execute("DELETE FROM Orders WHERE order_id = ?", (order_id,))
            conn.commit()
            return cur.rowcount

    def list(self, limit: int = 50) -> list[tuple[Any, ...]]:
        """List orders up to `limit` rows."""
        with get_db_connection(self.conn_str, self.local_sqlite_path) as conn:
            cur = conn.cursor()
            if os.getenv("USE_LIVE_DB", "0") == "1":
                cur.execute(
                    "SELECT TOP (?) order_id, customer_id, product_id, quantity, total_amount, status "
                    "FROM Orders ORDER BY order_id",
                    (limit,),
                )
            else:
                cur.execute(
                    "SELECT order_id, customer_id, product_id, quantity, total_amount, status "
                    "FROM Orders ORDER BY order_id LIMIT ?",
                    (limit,),
                )
            return cur.fetchall()

    def place_order_proc(self, customer_id: int, product_id: int, quantity: int) -> bool:
        """
        Task 2: Call usp_PlaceOrder via `{CALL ...}` and roll back if stock is insufficient.
        Returns True on commit, False on rollback.
        """
        with get_db_connection(self.conn_str, self.local_sqlite_path) as conn:
            cur = conn.cursor()
            try:
                if os.getenv("USE_LIVE_DB", "0") == "1":
                    cur.execute(
                        "DECLARE @oid INT; EXEC dbo.usp_PlaceOrder ?, ?, ?, @oid OUTPUT; SELECT @oid;",
                        (customer_id, product_id, quantity),
                    )
                else:
                    cur.execute("{CALL usp_PlaceOrder(?, ?, ?)}", (customer_id, product_id, quantity))
                conn.commit()
                return True
            except Exception as exc:
                conn.rollback()
                print(f"[ROLLBACK] usp_PlaceOrder(cust={customer_id}, prod={product_id}, qty={quantity}) failed: {exc}")
                return False

    def unsafe_search_by_status(self, user_input: str) -> list[tuple[Any, ...]]:
        """Task 3 (VULNERABLE): String-formatted SQL vulnerable to injection."""
        with get_db_connection(self.conn_str, self.local_sqlite_path) as conn:
            cur = conn.cursor()
            query = f"SELECT order_id, customer_id, status FROM Orders WHERE status = '{user_input}'"
            cur.execute(query)
            return cur.fetchall()

    def safe_search_by_status(self, user_input: str) -> list[tuple[Any, ...]]:
        """Task 3 (SAFE): Parameterised query prevents SQL injection."""
        with get_db_connection(self.conn_str, self.local_sqlite_path) as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT order_id, customer_id, status FROM Orders WHERE status = ?",
                (user_input,),
            )
            return cur.fetchall()

    def read_order_summary_views(self) -> dict[str, Any]:
        """Task 4: Read vw_order_summary using fetchone, fetchmany, and fetchall."""
        with get_db_connection(self.conn_str, self.local_sqlite_path) as conn:
            cur = conn.cursor()
            cur.execute("SELECT order_id, customer_id, product_name, quantity, total_amount, status FROM vw_order_summary")
            first_row = cur.fetchone()

            cur.execute("SELECT order_id, customer_id, product_name, quantity, total_amount, status FROM vw_order_summary")
            batch_rows = cur.fetchmany(3)

            cur.execute("SELECT order_id, customer_id, product_name, quantity, total_amount, status FROM vw_order_summary")
            all_rows = cur.fetchall()

            return {
                "fetchone": first_row,
                "fetchmany_3": batch_rows,
                "fetchall_count": len(all_rows),
            }
