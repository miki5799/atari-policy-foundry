"""Sparse outer-loop memory for counterexample-guided structural repair."""

from __future__ import annotations

import json
import sqlite3
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Mapping


@dataclass(frozen=True)
class Counterexample:
    episode_id: str
    step: int
    kind: str
    signature: str
    artifact_revision: str
    details: Mapping[str, Any]


class CounterexampleStore:
    """Idempotent counterexample and repair-attempt storage."""

    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(path)
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS counterexamples (
                episode_id TEXT NOT NULL,
                step INTEGER NOT NULL,
                kind TEXT NOT NULL,
                signature TEXT NOT NULL,
                artifact_revision TEXT NOT NULL,
                details_json TEXT NOT NULL,
                PRIMARY KEY (episode_id, step, kind, signature, artifact_revision)
            )
            """
        )
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS repair_attempts (
                revision TEXT PRIMARY KEY,
                parent_revision TEXT,
                signature TEXT NOT NULL,
                operator TEXT NOT NULL,
                hypothesis TEXT NOT NULL,
                predicted_change TEXT NOT NULL,
                result_json TEXT NOT NULL
            )
            """
        )
        self.connection.commit()

    def add(self, counterexample: Counterexample) -> None:
        self.connection.execute(
            """
            INSERT OR IGNORE INTO counterexamples VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                counterexample.episode_id,
                counterexample.step,
                counterexample.kind,
                counterexample.signature,
                counterexample.artifact_revision,
                json.dumps(dict(counterexample.details), sort_keys=True),
            ),
        )
        self.connection.commit()

    def record_attempt(
        self,
        *,
        revision: str,
        parent_revision: str | None,
        signature: str,
        operator: str,
        hypothesis: str,
        predicted_change: str,
        result: Mapping[str, Any],
    ) -> None:
        if operator not in {"structural_repair", "teacher_student"}:
            raise ValueError("unknown repair operator")
        self.connection.execute(
            """
            INSERT OR REPLACE INTO repair_attempts VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                revision,
                parent_revision,
                signature,
                operator,
                hypothesis,
                predicted_change,
                json.dumps(dict(result), sort_keys=True),
            ),
        )
        self.connection.commit()

    def clusters(self) -> list[dict[str, Any]]:
        rows = self.connection.execute(
            """
            SELECT signature, kind, COUNT(*)
            FROM counterexamples
            GROUP BY signature, kind
            ORDER BY COUNT(*) DESC, signature
            """
        ).fetchall()
        return [
            {"signature": signature, "kind": kind, "count": count}
            for signature, kind, count in rows
        ]

    def attempts_per_signature(self) -> Counter[str]:
        rows = self.connection.execute(
            "SELECT signature, COUNT(*) FROM repair_attempts GROUP BY signature"
        ).fetchall()
        return Counter({signature: count for signature, count in rows})

    def should_escalate(self, signature: str, threshold: int = 3) -> bool:
        """Operational section-6 rule; it does not prescribe the next design."""
        return self.attempts_per_signature()[signature] >= threshold

    def close(self) -> None:
        self.connection.close()

    def __enter__(self) -> CounterexampleStore:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
