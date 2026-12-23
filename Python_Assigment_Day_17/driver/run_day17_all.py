"""Driver script for Day 17 (Sets 1, 2, and 3) generating verifiable console evidence."""

from __future__ import annotations

import os
import sys
from concurrent.futures import ThreadPoolExecutor

# Ensure Python_Assigment_Day_17 is on sys.path
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.dao.learner_feedback_repo import (  # noqa: E402
    DatabaseUnavailableError,
    FeedbackRepository,
    LearnerDAO,
    LearnerProfileService,
)
from src.dao.order_dao import OrderDAO  # noqa: E402
from src.db_connection import (  # noqa: E402
    get_db_connection,
    get_thread_id,
    init_local_sqlite_schema,
    redact_connection_string,
)
from src.set2_transfer_service import (  # noqa: E402
    TransferRequest,
    TransferService,
    demo_race_condition_and_lock,
    run_gil_experiment,
)

DB_PATH = os.path.join(ROOT_DIR, "day17_local.db")


def seed_local_db() -> None:
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    init_local_sqlite_schema(DB_PATH)
    with get_db_connection(local_sqlite_path=DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("INSERT INTO Inventory VALUES (101, 'Wireless Mouse', 25.00, 30)")
        cur.execute("INSERT INTO Inventory VALUES (102, 'Mechanical Keyboard', 80.00, 2)")
        cur.execute("INSERT INTO BankAccounts VALUES (1, 'Alice', 1000.00)")
        cur.execute("INSERT INTO BankAccounts VALUES (2, 'Bob', 500.00)")
        for lid in range(1, 51):
            cur.execute("INSERT INTO Learners VALUES (?, ?, ?)", (lid, f"Learner {lid}", f"l{lid}@example.com"))
            cur.execute("INSERT INTO Enrolments (learner_id, course_code, progress_pct, status) VALUES (?, 'PY-101', 85.0, 'ACTIVE')", (lid,))
        conn.commit()


def run_set1() -> None:
    print("=" * 70)
    print("SET 1: Order Service Persistence Layer")
    print("=" * 70)
    dao = OrderDAO(local_sqlite_path=DB_PATH)

    oid = dao.create(customer_id=10, product_id=101, quantity=2, total_amount=50.0, status="PENDING")
    print(f"Created order ID: {oid} -> {dao.get_by_id(oid)}")
    dao.update_status(oid, "SHIPPED")
    print(f"Updated order ID: {oid} -> {dao.get_by_id(oid)}")

    # Task 2: Stored proc rollback when stock is insufficient (product 102 has stock 2, request 5)
    ok = dao.place_order_proc(customer_id=11, product_id=102, quantity=5)
    print(f"Stored proc with insufficient stock committed? {ok}")

    # Task 3: SQL Injection demo vs parameterised query
    payload = "SHIPPED' OR '1'='1"
    unsafe_rows = dao.unsafe_search_by_status(payload)
    safe_rows = dao.safe_search_by_status(payload)
    print(f"SQL Injection (unsafe string format) returned {len(unsafe_rows)} row(s): {unsafe_rows}")
    print(f"Parameterised query (safe) returned {len(safe_rows)} row(s): {safe_rows}")

    # Task 4: View fetchone / fetchmany / fetchall
    dao.place_order_proc(customer_id=12, product_id=101, quantity=1)
    dao.place_order_proc(customer_id=13, product_id=101, quantity=2)
    dao.place_order_proc(customer_id=14, product_id=101, quantity=1)
    views = dao.read_order_summary_views()
    print(f"vw_order_summary fetchone: {views['fetchone']}")
    print(f"vw_order_summary fetchmany(3): {len(views['fetchmany_3'])} rows")
    print(f"vw_order_summary fetchall count: {views['fetchall_count']}")

    # Task 5: 20 concurrent orders via ThreadPoolExecutor (one connection per thread)
    def place_one(idx: int) -> tuple[int, bool]:
        tid = get_thread_id()
        res = dao.place_order_proc(customer_id=200 + idx, product_id=101, quantity=1)
        return tid, res

    with ThreadPoolExecutor(max_workers=8) as pool:
        outcomes = list(pool.map(place_one, range(20)))
    distinct_threads = len({tid for tid, _ in outcomes})
    succeeded = sum(1 for _, ok_flag in outcomes if ok_flag)
    print(f"20 concurrent orders placed across {distinct_threads} threads -> succeeded={succeeded}/20")


def run_set2() -> None:
    print("\n" + "=" * 70)
    print("SET 2: Bank Transfer Service with Concurrency")
    print("=" * 70)
    race = demo_race_condition_and_lock()
    print(f"Race condition demo -> expected={race['expected']}, unsafe={race['unsafe_balance']}, with_lock={race['safe_balance']}")

    gil = run_gil_experiment()
    print(f"GIL experiment timing (seconds): {gil}")

    svc = TransferService(local_sqlite_path=DB_PATH)
    res_fail = svc.transfer_transactional(1, 2, 150.0, simulate_failure=True)
    print(f"Simulated mid-transfer failure -> {res_fail}")
    res_proc = svc.transfer_via_stored_proc(1, 2, 100.0)
    print(f"Stored proc usp_TransferFunds OUTPUT -> {res_proc}")

    queued = svc.run_queued_transfers([
        TransferRequest(1, 2, 50.0),
        TransferRequest(2, 1, 25.0),
        TransferRequest(1, 2, 999999.0),  # insufficient funds -> rollback
    ])
    for item in queued:
        print(f"Queue worker result: {item}")


def run_set3() -> None:
    print("\n" + "=" * 70)
    print("SET 3: Learner Feedback and Activity Store")
    print("=" * 70)
    repo = FeedbackRepository()
    indexes = repo.ensure_indexes()
    print(f"Activity log indexes created: {indexes}")

    for lid in range(1, 51):
        repo.insert_feedback(lid, "PY-101", 5 if lid % 2 == 0 else 4, f"Great course #{lid}")
    repo.update_feedback_rating(1, "PY-101", 5)

    learner_dao = LearnerDAO(local_sqlite_path=DB_PATH)
    service = LearnerProfileService(learner_dao, repo)
    print(f"Combined SQL+Mongo profile for learner 1: {service.get_combined_profile(1)}")

    bench = service.load_50_learners_concurrently(list(range(1, 51)), simulated_io_delay=0.01)
    print(f"50-learner concurrent load benchmark: {bench}")

    # Demonstrate password redaction & connection failure handling
    raw_uri = "mongodb://admin:MySecretPass123@unreachable-host:27017/"
    print(f"Redacted URI for logs: {redact_connection_string(raw_uri)}")
    os.environ["USE_LIVE_MONGO"] = "1"
    try:
        failing_repo = FeedbackRepository(mongo_uri=raw_uri, max_retries=2, retry_delay=0.05)
        failing_repo.find_feedback(1)
    except DatabaseUnavailableError as exc:
        print(f"Handled connection failure cleanly: {exc}")
    finally:
        os.environ["USE_LIVE_MONGO"] = "0"


if __name__ == "__main__":
    seed_local_db()
    run_set1()
    run_set2()
    run_set3()
