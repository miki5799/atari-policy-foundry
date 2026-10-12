"""Transactional, machine-readable experience and policy genealogy store."""

from __future__ import annotations

import json
import sqlite3
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterable, Iterator, Mapping

from .types import BeliefState, Event


SCHEMA_VERSION = 2


def _json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)


class ExperienceStore:
    """Own complete episodes, sparse events, counterexamples, and revisions."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.path)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.execute("PRAGMA journal_mode = WAL")
        self._create_schema()

    def _create_schema(self) -> None:
        self.connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS metadata (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS policies (
                revision TEXT PRIMARY KEY,
                parent_revision TEXT,
                created_at REAL NOT NULL,
                representation TEXT NOT NULL,
                strategy_family TEXT NOT NULL,
                artifact_hash TEXT,
                manifest_json TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS episodes (
                episode_id TEXT PRIMARY KEY,
                environment TEXT NOT NULL,
                seed_role TEXT NOT NULL,
                seed TEXT,
                policy_revision TEXT NOT NULL,
                regime_json TEXT NOT NULL,
                started_at REAL NOT NULL,
                ended_at REAL,
                outcome TEXT,
                episode_return REAL,
                steps INTEGER,
                FOREIGN KEY(policy_revision) REFERENCES policies(revision)
            );
            CREATE TABLE IF NOT EXISTS steps (
                episode_id TEXT NOT NULL,
                step INTEGER NOT NULL,
                requested_action TEXT,
                reward REAL NOT NULL,
                terminated INTEGER NOT NULL,
                truncated INTEGER NOT NULL,
                scene_id TEXT NOT NULL,
                active_skill TEXT,
                belief_json TEXT NOT NULL,
                PRIMARY KEY(episode_id, step),
                FOREIGN KEY(episode_id) REFERENCES episodes(episode_id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS tracks (
                episode_id TEXT NOT NULL,
                step INTEGER NOT NULL,
                track_id INTEGER NOT NULL,
                category TEXT NOT NULL,
                x REAL NOT NULL,
                y REAL NOT NULL,
                width REAL NOT NULL,
                height REAL NOT NULL,
                vx REAL NOT NULL,
                vy REAL NOT NULL,
                confidence REAL NOT NULL,
                identity_confidence REAL NOT NULL,
                missed_steps INTEGER NOT NULL,
                hud INTEGER NOT NULL,
                PRIMARY KEY(episode_id, step, track_id),
                FOREIGN KEY(episode_id, step) REFERENCES steps(episode_id, step)
                    ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS events (
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                episode_id TEXT NOT NULL,
                step INTEGER NOT NULL,
                kind TEXT NOT NULL,
                name TEXT NOT NULL,
                value REAL NOT NULL,
                details_json TEXT NOT NULL,
                FOREIGN KEY(episode_id) REFERENCES episodes(episode_id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS counterexamples (
                counterexample_id TEXT PRIMARY KEY,
                episode_id TEXT NOT NULL,
                step INTEGER NOT NULL,
                kind TEXT NOT NULL,
                signature TEXT NOT NULL,
                cluster_id TEXT,
                policy_revision TEXT NOT NULL,
                evidence_json TEXT NOT NULL,
                UNIQUE(episode_id, step, kind, signature, policy_revision),
                FOREIGN KEY(episode_id) REFERENCES episodes(episode_id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS hypotheses (
                candidate_revision TEXT PRIMARY KEY,
                parent_revision TEXT,
                counterexample_signature TEXT NOT NULL,
                strategy_family TEXT NOT NULL,
                representation TEXT NOT NULL,
                hypothesis TEXT NOT NULL,
                predicted_effect TEXT NOT NULL,
                falsification TEXT NOT NULL,
                created_at REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'proposed',
                result_json TEXT
            );
            CREATE TABLE IF NOT EXISTS archives (
                archive_name TEXT NOT NULL,
                descriptor TEXT NOT NULL,
                policy_revision TEXT NOT NULL,
                quality REAL NOT NULL,
                evaluation_json TEXT NOT NULL,
                PRIMARY KEY(archive_name, descriptor)
            );
            CREATE TABLE IF NOT EXISTS skill_executions (
                execution_id TEXT PRIMARY KEY,
                episode_id TEXT NOT NULL,
                skill_name TEXT NOT NULL,
                start_step INTEGER NOT NULL,
                end_step INTEGER NOT NULL,
                start_scene TEXT NOT NULL,
                end_scene TEXT NOT NULL,
                success INTEGER NOT NULL,
                reason TEXT NOT NULL,
                progress REAL NOT NULL,
                details_json TEXT NOT NULL,
                FOREIGN KEY(episode_id) REFERENCES episodes(episode_id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS learned_models (
                episode_id TEXT NOT NULL,
                model_name TEXT NOT NULL,
                model_json TEXT NOT NULL,
                PRIMARY KEY(episode_id, model_name),
                FOREIGN KEY(episode_id) REFERENCES episodes(episode_id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS teacher_labels (
                label_id TEXT PRIMARY KEY,
                dataset_id TEXT NOT NULL,
                seed TEXT,
                round_index INTEGER,
                step INTEGER NOT NULL,
                student_revision TEXT,
                student_action TEXT,
                teacher_action TEXT NOT NULL,
                margin REAL,
                action_values_json TEXT NOT NULL,
                belief_json TEXT NOT NULL,
                diagnostics_json TEXT NOT NULL,
                UNIQUE(dataset_id, seed, round_index, step, student_revision)
            );
            CREATE INDEX IF NOT EXISTS idx_events_kind_name ON events(kind, name);
            CREATE INDEX IF NOT EXISTS idx_counterexamples_signature
                ON counterexamples(signature, kind);
            CREATE INDEX IF NOT EXISTS idx_steps_scene ON steps(scene_id);
            CREATE INDEX IF NOT EXISTS idx_teacher_labels_dataset
                ON teacher_labels(dataset_id, seed, round_index, step);
            """
        )
        self.connection.execute(
            "INSERT OR REPLACE INTO metadata(key, value) VALUES('schema_version', ?)",
            (str(SCHEMA_VERSION),),
        )
        self.connection.commit()

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        try:
            with self.connection:
                yield self.connection
        except Exception:
            self.connection.rollback()
            raise

    def register_policy(
        self,
        revision: str,
        *,
        parent_revision: str | None = None,
        representation: str = "unspecified",
        strategy_family: str = "unspecified",
        artifact_hash: str | None = None,
        manifest: Mapping[str, Any] | None = None,
    ) -> None:
        self.connection.execute(
            """
            INSERT INTO policies VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(revision) DO UPDATE SET
                parent_revision=excluded.parent_revision,
                representation=excluded.representation,
                strategy_family=excluded.strategy_family,
                artifact_hash=excluded.artifact_hash,
                manifest_json=excluded.manifest_json
            """,
            (
                revision,
                parent_revision,
                time.time(),
                representation,
                strategy_family,
                artifact_hash,
                _json(dict(manifest or {})),
            ),
        )
        self.connection.commit()

    def start_episode(
        self,
        *,
        environment: str,
        seed_role: str,
        policy_revision: str,
        seed: int | str | None = None,
        regime: Mapping[str, Any] | None = None,
        episode_id: str | None = None,
    ) -> str:
        if seed_role not in {"diagnostic", "search", "held_out"}:
            raise ValueError(f"invalid seed role: {seed_role}")
        episode_id = episode_id or uuid.uuid4().hex
        self.connection.execute(
            """
            INSERT INTO episodes(
                episode_id, environment, seed_role, seed, policy_revision,
                regime_json, started_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                episode_id,
                environment,
                seed_role,
                None if seed is None else str(seed),
                policy_revision,
                _json(dict(regime or {})),
                time.time(),
            ),
        )
        self.connection.commit()
        return episode_id

    def append_step(
        self,
        episode_id: str,
        belief: BeliefState,
        *,
        requested_action: int | str | None,
        reward: float,
        terminated: bool,
        truncated: bool,
        events: Iterable[Event] = (),
    ) -> None:
        action = None if requested_action is None else str(requested_action)
        with self.transaction() as connection:
            connection.execute(
                """
                INSERT INTO steps VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    episode_id,
                    belief.episode_step,
                    action,
                    float(reward),
                    int(terminated),
                    int(truncated),
                    belief.scene_id,
                    belief.active_skill,
                    _json(belief.to_dict()),
                ),
            )
            connection.executemany(
                """
                INSERT INTO tracks VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        episode_id,
                        belief.episode_step,
                        track.track_id,
                        track.category,
                        track.x,
                        track.y,
                        track.width,
                        track.height,
                        track.vx,
                        track.vy,
                        track.confidence,
                        track.identity_confidence,
                        track.missed_steps,
                        int(track.hud),
                    )
                    for track in belief.tracks
                ],
            )
            connection.executemany(
                """
                INSERT INTO events(episode_id, step, kind, name, value, details_json)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        episode_id,
                        event.step,
                        event.kind,
                        event.name,
                        float(event.value),
                        _json(dict(event.details)),
                    )
                    for event in events
                ],
            )

    def end_episode(
        self,
        episode_id: str,
        *,
        outcome: str,
        episode_return: float,
        steps: int,
    ) -> None:
        self.connection.execute(
            """
            UPDATE episodes SET ended_at=?, outcome=?, episode_return=?, steps=?
            WHERE episode_id=?
            """,
            (time.time(), outcome, float(episode_return), int(steps), episode_id),
        )
        self.connection.commit()

    def add_counterexample(
        self,
        *,
        episode_id: str,
        step: int,
        kind: str,
        signature: str,
        policy_revision: str,
        evidence: Mapping[str, Any],
        cluster_id: str | None = None,
    ) -> str:
        counterexample_id = uuid.uuid5(
            uuid.NAMESPACE_URL,
            f"{episode_id}:{step}:{kind}:{signature}:{policy_revision}",
        ).hex
        self.connection.execute(
            """
            INSERT OR IGNORE INTO counterexamples VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                counterexample_id,
                episode_id,
                step,
                kind,
                signature,
                cluster_id,
                policy_revision,
                _json(dict(evidence)),
            ),
        )
        self.connection.commit()
        return counterexample_id

    def record_hypothesis(
        self,
        *,
        candidate_revision: str,
        parent_revision: str | None,
        counterexample_signature: str,
        strategy_family: str,
        representation: str,
        hypothesis: str,
        predicted_effect: str,
        falsification: str,
    ) -> None:
        self.connection.execute(
            """
            INSERT INTO hypotheses(
                candidate_revision, parent_revision, counterexample_signature,
                strategy_family, representation, hypothesis, predicted_effect,
                falsification, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                candidate_revision,
                parent_revision,
                counterexample_signature,
                strategy_family,
                representation,
                hypothesis,
                predicted_effect,
                falsification,
                time.time(),
            ),
        )
        self.connection.commit()

    def finish_hypothesis(
        self,
        candidate_revision: str,
        *,
        status: str,
        result: Mapping[str, Any],
    ) -> None:
        if status not in {"retained", "rejected", "inconclusive"}:
            raise ValueError(f"invalid hypothesis status: {status}")
        self.connection.execute(
            "UPDATE hypotheses SET status=?, result_json=? WHERE candidate_revision=?",
            (status, _json(dict(result)), candidate_revision),
        )
        self.connection.commit()

    def failed_hypotheses(
        self,
        counterexample_signature: str,
    ) -> list[dict[str, Any]]:
        rows = self.connection.execute(
            """
            SELECT * FROM hypotheses
            WHERE counterexample_signature=? AND status='rejected'
            ORDER BY created_at
            """,
            (counterexample_signature,),
        ).fetchall()
        return [dict(row) for row in rows]

    def archive(
        self,
        *,
        archive_name: str,
        descriptor: str,
        policy_revision: str,
        quality: float,
        evaluation: Mapping[str, Any],
    ) -> None:
        self.connection.execute(
            "INSERT OR REPLACE INTO archives VALUES (?, ?, ?, ?, ?)",
            (archive_name, descriptor, policy_revision, quality, _json(dict(evaluation))),
        )
        self.connection.commit()

    def record_skill_execution(
        self,
        *,
        episode_id: str,
        skill_name: str,
        start_step: int,
        end_step: int,
        start_scene: str,
        end_scene: str,
        success: bool,
        reason: str,
        progress: float,
        details: Mapping[str, Any] | None = None,
    ) -> str:
        execution_id = uuid.uuid4().hex
        self.connection.execute(
            "INSERT INTO skill_executions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                execution_id,
                episode_id,
                skill_name,
                start_step,
                end_step,
                start_scene,
                end_scene,
                int(success),
                reason,
                float(progress),
                _json(dict(details or {})),
            ),
        )
        self.connection.commit()
        return execution_id

    def record_model(
        self,
        *,
        episode_id: str,
        model_name: str,
        model: Mapping[str, Any],
    ) -> None:
        self.connection.execute(
            "INSERT OR REPLACE INTO learned_models VALUES (?, ?, ?)",
            (episode_id, model_name, _json(dict(model))),
        )
        self.connection.commit()

    def record_teacher_label(
        self,
        *,
        dataset_id: str,
        step: int,
        teacher_action: int | str,
        belief: Mapping[str, Any],
        seed: int | str | None = None,
        round_index: int | None = None,
        student_revision: str | None = None,
        student_action: int | str | None = None,
        margin: float | None = None,
        action_values: Mapping[int | str, float] | None = None,
        diagnostics: Mapping[str, Any] | None = None,
    ) -> str:
        label_id = uuid.uuid5(
            uuid.NAMESPACE_URL,
            ":".join(
                (
                    dataset_id,
                    str(seed),
                    str(round_index),
                    str(step),
                    str(student_revision),
                )
            ),
        ).hex
        self.connection.execute(
            """
            INSERT OR REPLACE INTO teacher_labels VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
            """,
            (
                label_id,
                dataset_id,
                None if seed is None else str(seed),
                round_index,
                int(step),
                student_revision,
                None if student_action is None else str(student_action),
                str(teacher_action),
                margin,
                _json(dict(action_values or {})),
                _json(dict(belief)),
                _json(dict(diagnostics or {})),
            ),
        )
        self.connection.commit()
        return label_id

    def fetch_teacher_labels(
        self,
        *,
        dataset_id: str | None = None,
    ) -> list[dict[str, Any]]:
        if dataset_id is None:
            rows = self.connection.execute(
                "SELECT * FROM teacher_labels ORDER BY dataset_id, seed, round_index, step"
            ).fetchall()
        else:
            rows = self.connection.execute(
                """
                SELECT * FROM teacher_labels WHERE dataset_id=?
                ORDER BY seed, round_index, step
                """,
                (dataset_id,),
            ).fetchall()
        return [
            dict(row)
            | {
                "action_values": json.loads(row["action_values_json"]),
                "belief": json.loads(row["belief_json"]),
                "diagnostics": json.loads(row["diagnostics_json"]),
            }
            for row in rows
        ]

    def fetch_episode(self, episode_id: str) -> dict[str, Any]:
        episode = self.connection.execute(
            "SELECT * FROM episodes WHERE episode_id=?", (episode_id,)
        ).fetchone()
        if episode is None:
            raise KeyError(episode_id)
        steps = self.connection.execute(
            "SELECT * FROM steps WHERE episode_id=? ORDER BY step", (episode_id,)
        ).fetchall()
        events = self.connection.execute(
            "SELECT * FROM events WHERE episode_id=? ORDER BY step, event_id",
            (episode_id,),
        ).fetchall()
        models = self.connection.execute(
            "SELECT * FROM learned_models WHERE episode_id=? ORDER BY model_name",
            (episode_id,),
        ).fetchall()
        return {
            "episode": dict(episode),
            "steps": [dict(row) | {"belief": json.loads(row["belief_json"])} for row in steps],
            "events": [dict(row) | {"details": json.loads(row["details_json"])} for row in events],
            "models": {
                row["model_name"]: json.loads(row["model_json"])
                for row in models
            },
        }

    def counterexample_clusters(
        self,
        *,
        policy_revision: str | None = None,
    ) -> list[dict[str, Any]]:
        where = "" if policy_revision is None else "WHERE policy_revision=?"
        values = () if policy_revision is None else (policy_revision,)
        rows = self.connection.execute(
            f"""
            SELECT kind, signature, COALESCE(cluster_id, signature) AS cluster_id,
                   COUNT(*) AS count, COUNT(DISTINCT episode_id) AS episodes
            FROM counterexamples
            {where}
            GROUP BY kind, signature, COALESCE(cluster_id, signature)
            ORDER BY count DESC, kind, signature
            """,
            values,
        ).fetchall()
        return [dict(row) for row in rows]

    def recluster_counterexamples(self, *, episode_id: str | None = None) -> int:
        """Cluster persisted failures and write stable cluster identifiers back."""
        from .failures import FailureEvidence, cluster_failures

        if episode_id is None:
            rows = self.connection.execute(
                "SELECT * FROM counterexamples ORDER BY episode_id, step"
            ).fetchall()
        else:
            rows = self.connection.execute(
                "SELECT * FROM counterexamples WHERE episode_id=? ORDER BY step",
                (episode_id,),
            ).fetchall()
        failures = []
        ids = []
        for row in rows:
            evidence = json.loads(row["evidence_json"])
            allowed = {
                name: evidence[name]
                for name in FailureEvidence.__dataclass_fields__
                if name in evidence
            }
            if "nearby_categories" in allowed:
                allowed["nearby_categories"] = tuple(allowed["nearby_categories"])
            failures.append(FailureEvidence(**allowed))
            ids.append(row["counterexample_id"])
        clustered = cluster_failures(failures)
        with self.transaction() as connection:
            connection.executemany(
                "UPDATE counterexamples SET cluster_id=? WHERE counterexample_id=?",
                [(failure.cluster_id, identifier) for failure, identifier in zip(clustered, ids)],
            )
        return len(clustered)

    def close(self) -> None:
        self.connection.close()

    def __enter__(self) -> "ExperienceStore":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
