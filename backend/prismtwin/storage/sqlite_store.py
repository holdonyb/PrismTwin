"""Zero-dependency SQLite WAL store for PrismTwin simulation runs & checkpoints."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from prismtwin.models import SimulationResult


class SQLiteRunStore:
    def __init__(self, db_path: str | Path = "data/prismtwin.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA journal_mode=WAL;")
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS simulation_runs (
                    run_id TEXT PRIMARY KEY,
                    scenario_id TEXT NOT NULL,
                    strategy_id TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    payload_json TEXT NOT NULL
                )
                """
            )

    def save_run(self, result: SimulationResult) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO simulation_runs (run_id, scenario_id, strategy_id, payload_json)
                VALUES (?, ?, ?, ?)
                """,
                (
                    result.run_id,
                    result.scenario_id,
                    result.strategy_id,
                    result.model_dump_json(),
                ),
            )

    def get_run(self, run_id: str) -> SimulationResult | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload_json FROM simulation_runs WHERE run_id = ?",
                (run_id,),
            ).fetchone()
        if not row:
            return None
        return SimulationResult.model_validate(json.loads(row[0]))

    def list_recent_runs(self, limit: int = 20) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT run_id, scenario_id, strategy_id, created_at
                FROM simulation_runs
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [
            {
                "run_id": r[0],
                "scenario_id": r[1],
                "strategy_id": r[2],
                "created_at": r[3],
            }
            for r in rows
        ]
