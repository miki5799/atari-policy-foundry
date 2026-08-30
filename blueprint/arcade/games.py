"""Per-game configuration.  This is the only game-specific code in `arcade`."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


GAMES_DIR = Path(__file__).resolve().parent.parent / "games"


@dataclass(frozen=True)
class GameConfig:
    name: str
    environment_id: str
    ocatari_name: str
    frameskip: int
    repeat_action_probability: float
    grounding: str
    seed_panels: dict[str, tuple[int, ...]]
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
    path = GAMES_DIR / f"{name}.json"
    if not path.exists():
        available = ", ".join(sorted(p.stem for p in GAMES_DIR.glob("*.json")))
        raise FileNotFoundError(f"no game config {name!r}; available: {available}")
    raw = json.loads(path.read_text())
    return GameConfig(
        name=raw["name"],
        environment_id=raw["environment_id"],
        ocatari_name=raw["ocatari_name"],
        frameskip=raw["frameskip"],
        repeat_action_probability=raw["repeat_action_probability"],
        grounding=raw["grounding"],
        seed_panels={k: tuple(v) for k, v in raw["seed_panels"].items()},
        notes=raw.get("notes", ""),
    )


def available_games() -> tuple[str, ...]:
    return tuple(sorted(p.stem for p in GAMES_DIR.glob("*.json")))
