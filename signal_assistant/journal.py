"""Local SQLite journal for signal records; does not store credentials or screenshots."""
from __future__ import annotations

from contextlib import closing
import json
import sqlite3
from pathlib import Path
from typing import Optional

from .engine import Signal


class SignalJournal:
    def __init__(self, database_path: str | Path) -> None:
        # Resolve relative paths now, so later cwd changes cannot redirect the journal.
        self.database_path = str(Path(database_path).expanduser().resolve())
        Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as connection, connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS signals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    direction TEXT NOT NULL CHECK(direction IN ('CALL','PUT','WAIT')),
                    asset_name TEXT,
                    timeframe TEXT,
                    confidence_score REAL,
                    supporting_indicators TEXT NOT NULL,
                    trend_direction TEXT NOT NULL,
                    market_condition TEXT NOT NULL,
                    risk_level TEXT NOT NULL,
                    explanation TEXT NOT NULL,
                    review_condition TEXT NOT NULL,
                    quality_notes TEXT NOT NULL,
                    outcome TEXT CHECK(outcome IS NULL OR outcome IN ('CORRECT','INCORRECT','UNRESOLVED')),
                    evaluation_rule TEXT
                )
            """)

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def record(self, signal: Signal) -> int:
        if signal.direction not in {"CALL", "PUT", "WAIT"}:
            raise ValueError("Only CALL, PUT, or WAIT signals may be recorded")
        with closing(self._connect()) as connection, connection:
            cursor = connection.execute("""
                INSERT INTO signals (
                    timestamp, direction, asset_name, timeframe, confidence_score,
                    supporting_indicators, trend_direction, market_condition,
                    risk_level, explanation, review_condition, quality_notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                signal.timestamp, signal.direction, signal.asset_name, signal.timeframe,
                signal.confidence_score, json.dumps(signal.supporting_indicators),
                signal.trend_direction, signal.market_condition, signal.risk_level,
                signal.explanation, signal.review_condition, json.dumps(signal.quality_notes),
            ))
            return int(cursor.lastrowid)

    def record_outcome(self, signal_id: int, outcome: str, evaluation_rule: str) -> None:
        if outcome not in {"CORRECT", "INCORRECT", "UNRESOLVED"}:
            raise ValueError("outcome must be CORRECT, INCORRECT, or UNRESOLVED")
        if not evaluation_rule or not evaluation_rule.strip():
            raise ValueError("A documented evaluation_rule is required")
        with closing(self._connect()) as connection, connection:
            cursor = connection.execute(
                "UPDATE signals SET outcome = ?, evaluation_rule = ? WHERE id = ?",
                (outcome, evaluation_rule.strip(), signal_id),
            )
            if cursor.rowcount != 1:
                raise KeyError(f"Signal {signal_id} does not exist")

    def recent(self, limit: int = 100) -> list[dict]:
        if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1 or limit > 1000:
            raise ValueError("limit must be between 1 and 1000")
        with closing(self._connect()) as connection, connection:
            rows = connection.execute("SELECT * FROM signals ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        result = []
        for row in rows:
            item = dict(row)
            item["supporting_indicators"] = json.loads(item["supporting_indicators"])
            item["quality_notes"] = json.loads(item["quality_notes"])
            result.append(item)
        return result

    def verified_accuracy(self) -> Optional[float]:
        """Return accuracy only for resolved outcomes with explicit evaluation rules."""
        with closing(self._connect()) as connection, connection:
            rows = connection.execute("SELECT outcome FROM signals WHERE evaluation_rule IS NOT NULL AND outcome IN ('CORRECT','INCORRECT')").fetchall()
        if not rows:
            return None
        return sum(row["outcome"] == "CORRECT" for row in rows) / len(rows)
