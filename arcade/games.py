"""Per-environment configuration.  The only environment-aware code in `arcade`.

One directory per environment under `envs/`, holding its config, manual,
world model, artifacts and results.  Nothing here knows what any game is.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


ENVS_DIR = Path(__file__).resolve().parent.parent / "envs"


def env_dir(name: str) -> Path:
    """The directory owning every artifact for one environment."""
    return ENVS_DIR / name


@dataclass(frozen=True)
class GameConfig:
    name: str
    environment_id: str
    ocatari_name: str
    frameskip: int
    repeat_action_probability: float
    grounding: str
    seed_panels: dict[str, tuple[int, ...]]
    death_animation_slack: int | None = None
    control_speed: float | None = None
    notes: str = ""

    @property
    def probe_seeds(self) -> tuple[int, ...]:
        return self.seed_panels["probe"]

    @property
    def search_seeds(self) -> tuple[int, ...]:
        return self.seed_panels["search"]

    @property
    def held_out_seeds(self) -> tuple[int, ...]:
        return self.seed_panels["held_out"]


def load_game(name: str) -> GameConfig:
    path = env_dir(name) / "game.json"
    if not path.exists():
        available = ", ".join(available_games())
        raise FileNotFoundError(
            f"no environment {name!r} (expected {path}); available: {available}"
        )
    raw = json.loads(path.read_text())
    return GameConfig(
        name=raw["name"],
        environment_id=raw["environment_id"],
        ocatari_name=raw["ocatari_name"],
        frameskip=raw["frameskip"],
        repeat_action_probability=raw["repeat_action_probability"],
        grounding=raw["grounding"],
        seed_panels={k: tuple(v) for k, v in raw["seed_panels"].items()},
        death_animation_slack=raw.get("death_animation_slack"),
        control_speed=raw.get("control_speed"),
        notes=raw.get("notes", ""),
    )


def available_games() -> tuple[str, ...]:
    return tuple(sorted(p.parent.name for p in ENVS_DIR.glob("*/game.json")))
