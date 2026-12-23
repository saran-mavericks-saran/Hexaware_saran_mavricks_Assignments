"""Set 3: Learner Feedback (pymongo) and Progress (pyodbc) Store."""

from __future__ import annotations

import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Any

import pymongo
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError

from src.db_connection import get_db_connection, redact_connection_string

logger = logging.getLogger(__name__)


class DatabaseUnavailableError(RuntimeError):
    """Raised when database connectivity fails after configured retries."""


class _InMemoryCollection:
    """Offline fallback mimicking pymongo Collection API when MongoDB is not running."""

    def __init__(self, name: str) -> None:
        self.name = name
        self._docs: list[dict[str, Any]] = []
        self._indexes: list[dict[str, Any]] = []

    def create_index(self, keys: list[tuple[str, int]], **kwargs: Any) -> str:
        index_name = "_".join(f"{k}_{v}" for k, v in keys)
        self._indexes.append({"name": index_name, "keys": keys, **kwargs})
        return index_name

    def insert_one(self, doc: dict[str, Any]) -> dict[str, Any]:
        # Enforce unique index on (learner_id, event_id) if configured
        for idx in self._indexes:
            if idx.get("unique"):
                key_fields = [k for k, _ in idx["keys"]]
                for existing in self._docs:
                    if all(existing.get(f) == doc.get(f) for f in key_fields):
                        raise pymongo.errors.DuplicateKeyError(f"Duplicate key on {key_fields}")
        stored = dict(doc)
        stored.setdefault("_id", f"mem_{len(self._docs) + 1}")
        self._docs.append(stored)
        return {"inserted_id": stored["_id"]}

    def find(self, filter_query: dict[str, Any], projection: dict[str, int] | None = None) -> list[dict[str, Any]]:
        matched = [
            d for d in self._docs
            if all(d.get(k) == v for k, v in filter_query.items())
        ]
        if not projection:
            return [dict(d) for d in matched]
        out: list[dict[str, Any]] = []
        include_keys = {k for k, v in projection.items() if v == 1}
        exclude_keys = {k for k, v in projection.items() if v == 0}
        for d in matched:
            if include_keys:
                row = {k: d[k] for k in include_keys if k in d}
                if "_id" not in exclude_keys and "_id" in d:
                    row["_id"] = d["_id"]
            else:
                row = {k: v for k, v in d.items() if k not in exclude_keys}
            out.append(row)
        return out

    def update_one(self, filter_query: dict[str, Any], update_doc: dict[str, Any]) -> int:
        set_fields = update_doc.get("$set", {})
        for d in self._docs:
            if all(d.get(k) == v for k, v in filter_query.items()):
                d.update(set_fields)
                return 1
        return 0

    def delete_one(self, filter_query: dict[str, Any]) -> int:
        for i, d in enumerate(self._docs):
            if all(d.get(k) == v for k, v in filter_query.items()):
                self._docs.pop(i)
                return 1
        return 0


class FeedbackRepository:
    """Task 1 & 3 & 5: MongoDB repository with CRUD, indexes, retries, and password-safe logging."""

    def __init__(
        self,
        mongo_uri: str | None = None,
        db_name: str = "learning_platform",
        max_retries: int = 3,
        retry_delay: float = 0.2,
    ) -> None:
        self.mongo_uri = mongo_uri or os.getenv(
            "MONGO_URI", "mongodb://app_user:SuperSecretPass@localhost:27017/?authSource=admin"
        )
        self.db_name = db_name
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self._client: pymongo.MongoClient[Any] | None = None
        self._mem_feedback = _InMemoryCollection("learner_feedback")
        self._mem_activity = _InMemoryCollection("activity_logs")

    def _connect_live(self) -> pymongo.MongoClient[Any]:
        if self._client is None:
            safe_uri = redact_connection_string(self.mongo_uri)
            logger.info("Connecting to MongoDB: %s", safe_uri)
            self._client = pymongo.MongoClient(
                self.mongo_uri,
                serverSelectionTimeoutMS=1500,
                connectTimeoutMS=1500,
            )
        return self._client

    def _get_collections(self) -> tuple[Any, Any]:
        if os.getenv("USE_LIVE_MONGO", "0") == "1":
            last_err: Exception | None = None
            for attempt in range(1, self.max_retries + 1):
                try:
                    client = self._connect_live()
                    client.admin.command("ping")
                    db = client[self.db_name]
                    return db["learner_feedback"], db["activity_logs"]
                except (ConnectionFailure, ServerSelectionTimeoutError) as exc:
                    last_err = exc
                    safe_uri = redact_connection_string(self.mongo_uri)
                    logger.warning(
                        "MongoDB connection attempt %d/%d failed for %s: %s",
                        attempt,
                        self.max_retries,
                        safe_uri,
                        exc,
                    )
                    time.sleep(self.retry_delay)
            raise DatabaseUnavailableError(
                f"Unable to connect to MongoDB ({redact_connection_string(self.mongo_uri)}) "
                f"after {self.max_retries} attempts: {last_err}"
            )
        return self._mem_feedback, self._mem_activity

    def ensure_indexes(self) -> dict[str, str]:
        """Task 3: Create a unique index and a TTL index on activity_logs."""
        _, activity = self._get_collections()
        unique_idx = activity.create_index([("event_id", pymongo.ASCENDING)], unique=True)
        ttl_idx = activity.create_index([("created_at", pymongo.ASCENDING)], expireAfterSeconds=30 * 24 * 3600)
        return {"unique_index": unique_idx, "ttl_index": ttl_idx}

    def insert_feedback(self, learner_id: int, course_code: str, rating: int, comment: str) -> Any:
        feedback, _ = self._get_collections()
        doc = {
            "learner_id": learner_id,
            "course_code": course_code,
            "rating": rating,
            "comment": comment,
            "created_at": datetime.now(timezone.utc),
        }
        return feedback.insert_one(doc)

    def find_feedback(self, learner_id: int) -> list[dict[str, Any]]:
        feedback, _ = self._get_collections()
        # Filter and projection: exclude _id, return course_code, rating, comment
        cursor = feedback.find(
            {"learner_id": learner_id},
            {"_id": 0, "course_code": 1, "rating": 1, "comment": 1},
        )
        return list(cursor)

    def update_feedback_rating(self, learner_id: int, course_code: str, new_rating: int) -> int:
        feedback, _ = self._get_collections()
        res = feedback.update_one(
            {"learner_id": learner_id, "course_code": course_code},
            {"$set": {"rating": new_rating}},
        )
        return res.modified_count if hasattr(res, "modified_count") else int(res)

    def delete_feedback(self, learner_id: int, course_code: str) -> int:
        feedback, _ = self._get_collections()
        res = feedback.delete_one({"learner_id": learner_id, "course_code": course_code})
        return res.deleted_count if hasattr(res, "deleted_count") else int(res)

    def log_activity(self, event_id: str, learner_id: int, action: str) -> Any:
        _, activity = self._get_collections()
        return activity.insert_one(
            {
                "event_id": event_id,
                "learner_id": learner_id,
                "action": action,
                "created_at": datetime.now(timezone.utc),
            }
        )


class LearnerDAO:
    """Task 2: pyodbc DAO reading dbo.vw_learner_progress."""

    def __init__(self, conn_str: str | None = None, local_sqlite_path: str | None = None) -> None:
        self.conn_str = conn_str
        self.local_sqlite_path = local_sqlite_path

    def get_learner_progress(self, learner_id: int) -> list[dict[str, Any]]:
        with get_db_connection(self.conn_str, self.local_sqlite_path) as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT learner_id, full_name, course_code, progress_pct, status "
                "FROM vw_learner_progress WHERE learner_id = ?",
                (learner_id,),
            )
            rows = cur.fetchall()
            return [
                {
                    "learner_id": r[0],
                    "full_name": r[1],
                    "course_code": r[2],
                    "progress_pct": r[3],
                    "status": r[4],
                }
                for r in rows
            ]


class LearnerProfileService:
    """Combines SQL Server progress with MongoDB feedback."""

    def __init__(self, learner_dao: LearnerDAO, feedback_repo: FeedbackRepository) -> None:
        self.learner_dao = learner_dao
        self.feedback_repo = feedback_repo

    def get_combined_profile(self, learner_id: int, simulated_io_delay: float = 0.0) -> dict[str, Any]:
        if simulated_io_delay > 0:
            time.sleep(simulated_io_delay)
        progress = self.learner_dao.get_learner_progress(learner_id)
        feedback = self.feedback_repo.find_feedback(learner_id)
        return {
            "learner_id": learner_id,
            "sql_progress": progress,
            "mongo_feedback": feedback,
        }

    def load_50_learners_concurrently(self, learner_ids: list[int], simulated_io_delay: float = 0.02) -> dict[str, Any]:
        """Task 4: Compare sequential vs ThreadPoolExecutor for 50 learners."""
        t0 = time.perf_counter()
        for lid in learner_ids:
            self.get_combined_profile(lid, simulated_io_delay=simulated_io_delay)
        seq_time = time.perf_counter() - t0

        t0 = time.perf_counter()
        with ThreadPoolExecutor(max_workers=10) as pool:
            profiles = list(
                pool.map(lambda lid: self.get_combined_profile(lid, simulated_io_delay=simulated_io_delay), learner_ids)
            )
        conc_time = time.perf_counter() - t0

        return {
            "count": len(profiles),
            "sequential_s": round(seq_time, 4),
            "concurrent_s": round(conc_time, 4),
            "speedup": round(seq_time / max(conc_time, 1e-6), 2),
        }
