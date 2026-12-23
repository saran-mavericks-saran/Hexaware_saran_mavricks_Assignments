"""Set 2: Bank Transfer Service with Concurrency (Threads, Lock, GIL, Queue, pyodbc)."""

from __future__ import annotations

import os
import queue
import threading
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any

from src.db_connection import get_db_connection


# ----------------------------------------------------------------------------
# Task 1: Race Condition vs threading.Lock
# ----------------------------------------------------------------------------
def demo_race_condition_and_lock(num_threads: int = 10, increments_per_thread: int = 20000) -> dict[str, int]:
    """Demonstrate an unsynchronised race condition and its fix with threading.Lock."""
    unsafe_balance = 0

    def unsafe_worker() -> None:
        nonlocal unsafe_balance
        for _ in range(increments_per_thread):
            temp = unsafe_balance
            # Yield briefly to make race condition deterministic across Python versions
            if _ % 500 == 0:
                time.sleep(0.00001)
            unsafe_balance = temp + 1

    threads = [threading.Thread(target=unsafe_worker) for _ in range(num_threads)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    safe_balance = 0
    lock = threading.Lock()

    def safe_worker() -> None:
        nonlocal safe_balance
        for _ in range(increments_per_thread):
            with lock:
                temp = safe_balance
                if _ % 500 == 0:
                    time.sleep(0.00001)
                safe_balance = temp + 1

    threads = [threading.Thread(target=safe_worker) for _ in range(num_threads)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    expected = num_threads * increments_per_thread
    return {
        "expected": expected,
        "unsafe_balance": unsafe_balance,
        "safe_balance": safe_balance,
    }


# ----------------------------------------------------------------------------
# Task 2: GIL Timed Experiment (I/O-bound vs CPU-bound)
# ----------------------------------------------------------------------------
def _cpu_bound_task(n: int) -> int:
    total = 0
    for i in range(n):
        total += i * i
    return total


def _io_bound_task(delay: float) -> float:
    time.sleep(delay)
    return delay


def run_gil_experiment() -> dict[str, float]:
    """Compare ThreadPoolExecutor vs ProcessPoolExecutor on I/O-bound and CPU-bound tasks."""
    io_tasks = [0.08] * 8
    cpu_tasks = [400_000] * 4

    # I/O-bound sequential
    t0 = time.perf_counter()
    for d in io_tasks:
        _io_bound_task(d)
    io_seq = time.perf_counter() - t0

    # I/O-bound ThreadPoolExecutor
    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(_io_bound_task, io_tasks))
    io_threads = time.perf_counter() - t0

    # CPU-bound sequential
    t0 = time.perf_counter()
    for n in cpu_tasks:
        _cpu_bound_task(n)
    cpu_seq = time.perf_counter() - t0

    # CPU-bound ThreadPoolExecutor
    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(_cpu_bound_task, cpu_tasks))
    cpu_threads = time.perf_counter() - t0

    # CPU-bound ProcessPoolExecutor
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=4) as pool:
        list(pool.map(_cpu_bound_task, cpu_tasks))
    cpu_procs = time.perf_counter() - t0

    return {
        "io_seq_s": round(io_seq, 4),
        "io_threads_s": round(io_threads, 4),
        "cpu_seq_s": round(cpu_seq, 4),
        "cpu_threads_s": round(cpu_threads, 4),
        "cpu_processes_s": round(cpu_procs, 4),
    }


# ----------------------------------------------------------------------------
# Tasks 3, 4, 5: TransferService + Stored Procedure OUTPUT + queue.Queue
# ----------------------------------------------------------------------------
@dataclass
class TransferRequest:
    from_account: int
    to_account: int
    amount: float
    simulate_failure: bool = False


class TransferService:
    """Transactional bank transfer service using pyodbc and queue.Queue."""

    def __init__(self, conn_str: str | None = None, local_sqlite_path: str | None = None) -> None:
        self.conn_str = conn_str
        self.local_sqlite_path = local_sqlite_path

    def transfer_transactional(
        self, from_account: int, to_account: int, amount: float, simulate_failure: bool = False
    ) -> str:
        """
        Task 3: Explicit transaction: debit source, credit destination, commit,
        or rollback on any failure.
        """
        if amount <= 0:
            raise ValueError("Transfer amount must be positive")

        with get_db_connection(self.conn_str, self.local_sqlite_path, autocommit=False) as conn:
            cur = conn.cursor()
            try:
                cur.execute("SELECT balance FROM BankAccounts WHERE account_id = ?", (from_account,))
                src_row = cur.fetchone()
                if src_row is None:
                    raise ValueError(f"Source account {from_account} not found")
                if src_row[0] < amount:
                    raise ValueError(f"Insufficient funds in account {from_account}")

                cur.execute(
                    "UPDATE BankAccounts SET balance = balance - ? WHERE account_id = ?",
                    (amount, from_account),
                )

                if simulate_failure:
                    raise RuntimeError("Simulated mid-transfer failure after debit!")

                cur.execute(
                    "UPDATE BankAccounts SET balance = balance + ? WHERE account_id = ?",
                    (amount, to_account),
                )
                if cur.rowcount == 0:
                    raise ValueError(f"Destination account {to_account} not found")

                cur.execute(
                    "INSERT INTO TransferLedger (from_account, to_account, amount, status) "
                    "VALUES (?, ?, ?, 'COMPLETED')",
                    (from_account, to_account, amount),
                )
                conn.commit()
                return "COMMITTED"
            except Exception as exc:
                conn.rollback()
                return f"ROLLED_BACK: {exc}"

    def transfer_via_stored_proc(self, from_account: int, to_account: int, amount: float) -> str:
        """Task 4: Call usp_TransferFunds with OUTPUT status and handle errors."""
        with get_db_connection(self.conn_str, self.local_sqlite_path, autocommit=False) as conn:
            cur = conn.cursor()
            try:
                if os.getenv("USE_LIVE_DB", "0") == "1":
                    cur.execute(
                        "DECLARE @status NVARCHAR(100); "
                        "EXEC dbo.usp_TransferFunds ?, ?, ?, @status OUTPUT; "
                        "SELECT @status;",
                        (from_account, to_account, amount),
                    )
                    status_msg = str(cur.fetchone()[0])
                else:
                    cur.execute("{CALL usp_TransferFunds(?, ?, ?)}", (from_account, to_account, amount))
                    status_msg = str(conn.last_proc_output[0])

                if status_msg.startswith("FAILED"):
                    conn.rollback()
                else:
                    conn.commit()
                return status_msg
            except Exception as exc:
                conn.rollback()
                return f"FAILED: {exc}"

    def run_queued_transfers(self, requests: list[TransferRequest], num_producers: int = 2) -> list[str]:
        """Task 5: Producer threads push TransferRequests to queue.Queue; worker executes DB ops."""
        task_queue: queue.Queue[TransferRequest | None] = queue.Queue()
        results: list[str] = []

        mid = max(1, len(requests) // num_producers)
        chunks = [requests[i : i + mid] for i in range(0, len(requests), mid)]

        def producer(items: list[TransferRequest]) -> None:
            for item in items:
                task_queue.put(item)

        def worker() -> None:
            while True:
                req = task_queue.get()
                if req is None:
                    task_queue.task_done()
                    break
                outcome = self.transfer_transactional(
                    req.from_account, req.to_account, req.amount, req.simulate_failure
                )
                results.append(f"{req.from_account}->{req.to_account} (${req.amount}): {outcome}")
                task_queue.task_done()

        worker_thread = threading.Thread(target=worker, daemon=True)
        worker_thread.start()

        prod_threads = [threading.Thread(target=producer, args=(chunk,)) for chunk in chunks]
        for pt in prod_threads:
            pt.start()
        for pt in prod_threads:
            pt.join()

        task_queue.put(None)  # Sentinel to stop worker
        task_queue.join()
        worker_thread.join()
        return results
