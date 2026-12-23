# Day 17 – Threads and Database Connectivity (`pyodbc` & `pymongo`)

## Structure
- `sql/day17_schema.sql` — SQL Server tables, `vw_order_summary`, `usp_PlaceOrder`, `usp_TransferFunds` (with `OUTPUT`), and `vw_learner_progress`.
- `src/db_connection.py` — Context-managed per-thread connections, password redaction (`redact_connection_string`), and offline SQLite-ODBC adapter.
- `src/dao/order_dao.py` — **Set 1**: `OrderDAO` (`create`, `get_by_id`, `update_status`, `delete`, `list`, `usp_PlaceOrder`, SQL injection demo vs parameterised query, `fetchone`/`fetchmany`/`fetchall`).
- `src/set2_transfer_service.py` — **Set 2**: Race condition vs `threading.Lock`, GIL experiment (`ThreadPoolExecutor` vs `ProcessPoolExecutor`), `TransferService` transactions, `usp_TransferFunds` `OUTPUT`, and `queue.Queue` producer-consumer.
- `src/dao/learner_feedback_repo.py` — **Set 3**: `FeedbackRepository` (`pymongo`), `LearnerDAO` (`pyodbc`), `LearnerProfileService`, unique & TTL indexes, 50-learner concurrent load, and retry/timeout handling.
- `driver/run_day17_all.py` — End-to-end driver producing console evidence for all three sets.

## Key Design & Analysis Notes

### Set 1: `fetchone` vs `fetchmany` vs `fetchall` & Per-Thread Connections
- **`fetchone()`**: Streams one row at a time; O(1) client memory, ideal for single-row lookups or streaming huge result sets.
- **`fetchmany(size)`**: Buffers `size` rows per batch; balances network round-trips against bounded client memory.
- **`fetchall()`**: Loads the entire result set into a Python `list` in memory; convenient for small views but risky for large tables (O(N) memory).
- **One connection per thread**: `pyodbc.Connection` (and `sqlite3.Connection`) objects are not safe for concurrent cursor/transaction sharing across threads—sharing one connection causes interleaved transactions, protocol state corruption, or `ProgrammingError`. Using `get_db_connection()` inside each worker gives each thread an isolated connection and transaction boundary.

### Set 2: GIL Timing Table & Explanation
In CPython, the Global Interpreter Lock (GIL) allows only one thread to execute Python bytecode at a time:
- **I/O-bound work** (`time.sleep`, DB/network sockets) releases the GIL while waiting, so `ThreadPoolExecutor` overlaps wait times and achieves near-linear speedup.
- **CPU-bound work** (pure Python loops) holds the GIL, so `ThreadPoolExecutor` cannot parallelise across cores; `ProcessPoolExecutor` bypasses the GIL using separate OS processes (though small tasks pay process-spawn/IPC overhead on Windows).

Observed run (`driver/run_day17_all.py`):
| Workload | Sequential (s) | ThreadPoolExecutor (s) | ProcessPoolExecutor (s) |
|---|---:|---:|---:|
| I/O-bound (8 × 0.08s) | 0.6427 | 0.0845 | — |
| CPU-bound (4 × 400k loops) | 0.2673 | 0.2385 | 4.2471 |

### Set 3: Indexes & SQL vs MongoDB Responsibility
- **Unique index (`event_id_1`)**: Guarantees idempotency so retried activity events cannot create duplicate log entries.
- **TTL index (`created_at_1`, `expireAfterSeconds=2592000`)**: Automatically purges activity logs after 30 days without manual batch-delete jobs.
- **SQL vs MongoDB**: SQL Server owns structured, relational, ACID-critical records (`Learners`, `Enrolments`, `Orders`, `BankAccounts`), whereas MongoDB owns semi-structured, high-volume, schema-flexible documents (`learner_feedback`, `activity_logs`).
