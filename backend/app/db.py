"""SQLite database with two tables: jobs (background work) and runs (what a job was asked and what it produced)."""

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

TABLES = """
CREATE TABLE IF NOT EXISTS jobs (
    job_id       TEXT PRIMARY KEY,
    type         TEXT NOT NULL,
    label        TEXT NOT NULL,
    state        TEXT NOT NULL CHECK (state IN ('queued', 'running', 'succeeded', 'failed', 'canceled')),
    progress     REAL NOT NULL CHECK (progress BETWEEN 0 AND 1),
    error_json   TEXT,
    result_ref   TEXT,
    created_utc  TEXT NOT NULL,
    started_utc  TEXT,
    finished_utc TEXT
);
CREATE TABLE IF NOT EXISTS runs (
    run_id       TEXT PRIMARY KEY,
    job_id       TEXT NOT NULL REFERENCES jobs (job_id),
    request_json TEXT NOT NULL,
    result_json  TEXT NOT NULL,
    created_utc  TEXT NOT NULL
);
"""


def utc_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


class Database:
    def __init__(self, path: Path) -> None:
        self.path = path

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        """Open a connection, save on success, undo on error, and always close.

        Each call opens its own connection because SQLite connections cannot be shared between threads.
        """
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("PRAGMA foreign_keys = ON")
            with connection:
                yield connection
        finally:
            connection.close()

    def create_tables(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as connection:
            connection.executescript(TABLES)

    def save_run(self, run_id: str, job_id: str, request: dict[str, Any], result: dict[str, Any]) -> None:
        with self.connect() as connection:
            connection.execute(
                "INSERT INTO runs VALUES (?, ?, ?, ?, ?)",
                (run_id, job_id, json.dumps(request, allow_nan=False), json.dumps(result, allow_nan=False), utc_now()),
            )

    def list_run_results(self, job_type: str) -> list[dict[str, Any]]:
        """Results of all finished runs of one job type, newest first."""
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT result_json FROM runs JOIN jobs USING (job_id) WHERE type = ? AND state = 'succeeded'"
                " ORDER BY runs.created_utc DESC",
                (job_type,),
            ).fetchall()
        return [json.loads(row["result_json"]) for row in rows]

    def get_run_result(self, run_id: str) -> dict[str, Any] | None:
        with self.connect() as connection:
            row = connection.execute("SELECT result_json FROM runs WHERE run_id = ?", (run_id,)).fetchone()
        return None if row is None else json.loads(row["result_json"])
