"""SQLite memory for sketches, configurations, runs, episodes, and events."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Iterable, Mapping

from .records import (
    SCHEMA_VERSION,
    EpisodeEvent,
    EpisodeResult,
    Outcome,
    SeedRole,
    canonical_json,
    stable_hash,
)
from .sketch import Sketch


class ExperimentRegistry:
    """An idempotent evidence store; raw frames remain external artifacts."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.path)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.execute("PRAGMA journal_mode = WAL")
        self._migrate()

    def close(self) -> None:
        self.connection.close()

    def __enter__(self) -> "ExperimentRegistry":
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()

    def _migrate(self) -> None:
        version = self.connection.execute("PRAGMA user_version").fetchone()[0]
        if version not in (0, 1):
            raise RuntimeError(f"unsupported registry schema version {version}")
        if version == 1:
            return
        self.connection.executescript(
            """
            CREATE TABLE sketches (
                sketch_hash TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                revision TEXT NOT NULL,
                schema_json TEXT NOT NULL
            );
            CREATE TABLE configurations (
                config_hash TEXT PRIMARY KEY,
                sketch_hash TEXT NOT NULL REFERENCES sketches(sketch_hash),
                config_json TEXT NOT NULL
            );
            CREATE TABLE runs (
                run_id INTEGER PRIMARY KEY,
                run_key TEXT NOT NULL UNIQUE,
                config_hash TEXT NOT NULL REFERENCES configurations(config_hash),
                evaluator_id TEXT NOT NULL,
                seed_role TEXT NOT NULL,
                stage TEXT NOT NULL,
                spec_json TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('running', 'complete')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                completed_at TEXT
            );
            CREATE TABLE episodes (
                episode_id INTEGER PRIMARY KEY,
                run_id INTEGER NOT NULL REFERENCES runs(run_id),
                seed INTEGER NOT NULL,
                return_value REAL NOT NULL,
                steps INTEGER NOT NULL,
                outcome TEXT NOT NULL,
                metrics_json TEXT NOT NULL,
                artifact_refs_json TEXT NOT NULL,
                UNIQUE(run_id, seed)
            );
            CREATE TABLE events (
                event_id INTEGER PRIMARY KEY,
                episode_id INTEGER NOT NULL REFERENCES episodes(episode_id),
                kind TEXT NOT NULL,
                step INTEGER NOT NULL,
                failure INTEGER NOT NULL,
                value REAL,
                details_json TEXT NOT NULL
            );
            CREATE INDEX events_kind_index ON events(kind);
            CREATE INDEX runs_config_index ON runs(config_hash);
            PRAGMA user_version = 1;
            """
        )
        self.connection.commit()

    def register_sketch(self, sketch: Sketch[Any]) -> str:
        schema_json = canonical_json(sketch.schema)
        with self.connection:
            self.connection.execute(
                """
                INSERT INTO sketches(sketch_hash, name, revision, schema_json)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(sketch_hash) DO NOTHING
                """,
                (sketch.sketch_hash, sketch.name, sketch.revision, schema_json),
            )
        stored = self.connection.execute(
            "SELECT schema_json FROM sketches WHERE sketch_hash = ?",
            (sketch.sketch_hash,),
        ).fetchone()
        if stored is None or stored["schema_json"] != schema_json:
            raise RuntimeError("sketch hash collision or registry corruption")
        return sketch.sketch_hash

    def register_configuration(
        self, sketch: Sketch[Any], configuration: Mapping[str, Any]
    ) -> str:
        self.register_sketch(sketch)
        values = sketch.validate(configuration)
        config_hash = sketch.configuration_hash(values)
        config_json = canonical_json(values)
        with self.connection:
            self.connection.execute(
                """
                INSERT INTO configurations(config_hash, sketch_hash, config_json)
                VALUES (?, ?, ?)
                ON CONFLICT(config_hash) DO NOTHING
                """,
                (config_hash, sketch.sketch_hash, config_json),
            )
        stored = self.connection.execute(
            "SELECT sketch_hash, config_json FROM configurations WHERE config_hash = ?",
            (config_hash,),
        ).fetchone()
        if (
            stored is None
            or stored["sketch_hash"] != sketch.sketch_hash
            or stored["config_json"] != config_json
        ):
            raise RuntimeError("configuration hash collision or registry corruption")
        return config_hash

    def get_or_create_run(
        self,
        *,
        config_hash: str,
        evaluator_id: str,
        seed_role: SeedRole,
        stage: str,
        seeds: Iterable[int],
        max_steps: int | None,
        target_dynamics: Mapping[str, Any],
    ) -> tuple[int, bool]:
        seeds = tuple(int(seed) for seed in seeds)
        if not seeds or len(set(seeds)) != len(seeds):
            raise ValueError("run seeds must be non-empty and unique")
        if max_steps is not None and max_steps < 1:
            raise ValueError("max_steps must be positive or None")
        spec = {
            "schema_version": SCHEMA_VERSION,
            "config_hash": config_hash,
            "evaluator_id": evaluator_id,
            "seed_role": seed_role.value,
            "stage": stage,
            "seeds": list(seeds),
            "max_steps": max_steps,
            "target_dynamics": dict(target_dynamics),
        }
        spec_json = canonical_json(spec)
        run_key = stable_hash(spec)
        with self.connection:
            self.connection.execute(
                """
                INSERT INTO runs(
                    run_key, config_hash, evaluator_id, seed_role, stage,
                    spec_json, status
                ) VALUES (?, ?, ?, ?, ?, ?, 'running')
                ON CONFLICT(run_key) DO NOTHING
                """,
                (
                    run_key,
                    config_hash,
                    evaluator_id,
                    seed_role.value,
                    stage,
                    spec_json,
                ),
            )
        row = self.connection.execute(
            "SELECT run_id, status, spec_json FROM runs WHERE run_key = ?", (run_key,)
        ).fetchone()
        if row is None or row["spec_json"] != spec_json:
            raise RuntimeError("run hash collision or registry corruption")
        return int(row["run_id"]), row["status"] == "complete"

    def recorded_seeds(self, run_id: int) -> set[int]:
        return {
            int(row["seed"])
            for row in self.connection.execute(
                "SELECT seed FROM episodes WHERE run_id = ?", (run_id,)
            )
        }

    def record_episode(self, run_id: int, episode: EpisodeResult) -> None:
        payload = episode.as_dict()
        existing = self.connection.execute(
            "SELECT episode_id FROM episodes WHERE run_id = ? AND seed = ?",
            (run_id, episode.seed),
        ).fetchone()
        if existing is not None:
            stored = self._load_episode_row(int(existing["episode_id"]))
            if canonical_json(stored.as_dict()) != canonical_json(payload):
                raise ValueError(
                    f"seed {episode.seed} already has conflicting evidence in run {run_id}"
                )
            return
        with self.connection:
            cursor = self.connection.execute(
                """
                INSERT INTO episodes(
                    run_id, seed, return_value, steps, outcome, metrics_json,
                    artifact_refs_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    episode.seed,
                    float(episode.episode_return),
                    episode.steps,
                    episode.outcome.value,
                    canonical_json(episode.metrics),
                    canonical_json(episode.artifact_refs),
                ),
            )
            episode_id = int(cursor.lastrowid)
            self.connection.executemany(
                """
                INSERT INTO events(
                    episode_id, kind, step, failure, value, details_json
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        episode_id,
                        event.kind,
                        event.step,
                        int(event.failure),
                        event.value,
                        canonical_json(event.details),
                    )
                    for event in episode.events
                ],
            )

    def finish_run(self, run_id: int, expected_seeds: Iterable[int]) -> None:
        expected = {int(seed) for seed in expected_seeds}
        actual = self.recorded_seeds(run_id)
        if actual != expected:
            raise RuntimeError(
                f"cannot complete run {run_id}; missing={sorted(expected - actual)}, "
                f"extra={sorted(actual - expected)}"
            )
        with self.connection:
            self.connection.execute(
                """
                UPDATE runs SET status = 'complete', completed_at = CURRENT_TIMESTAMP
                WHERE run_id = ?
                """,
                (run_id,),
            )

    def load_episodes(self, run_id: int) -> tuple[EpisodeResult, ...]:
        episode_ids = [
            int(row["episode_id"])
            for row in self.connection.execute(
                """
                SELECT episode_id FROM episodes
                WHERE run_id = ? ORDER BY seed
                """,
                (run_id,),
            )
        ]
        return tuple(self._load_episode_row(episode_id) for episode_id in episode_ids)

    def _load_episode_row(self, episode_id: int) -> EpisodeResult:
        row = self.connection.execute(
            "SELECT * FROM episodes WHERE episode_id = ?", (episode_id,)
        ).fetchone()
        if row is None:
            raise KeyError(f"unknown episode {episode_id}")
        events = tuple(
            EpisodeEvent(
                kind=event["kind"],
                step=int(event["step"]),
                failure=bool(event["failure"]),
                value=event["value"],
                details=json.loads(event["details_json"]),
            )
            for event in self.connection.execute(
                "SELECT * FROM events WHERE episode_id = ? ORDER BY step, event_id",
                (episode_id,),
            )
        )
        return EpisodeResult(
            seed=int(row["seed"]),
            episode_return=float(row["return_value"]),
            steps=int(row["steps"]),
            outcome=Outcome(row["outcome"]),
            metrics=json.loads(row["metrics_json"]),
            events=events,
            artifact_refs=tuple(json.loads(row["artifact_refs_json"])),
        )

    def run_count(self) -> int:
        return int(self.connection.execute("SELECT COUNT(*) FROM runs").fetchone()[0])

    def table_counts(self) -> dict[str, int]:
        tables = ("sketches", "configurations", "runs", "episodes", "events")
        return {
            table: int(
                self.connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            )
            for table in tables
        }
