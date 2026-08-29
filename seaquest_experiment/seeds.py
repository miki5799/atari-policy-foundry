"""Frozen seed roles shared by search and evaluation."""

from __future__ import annotations

import json
from pathlib import Path


PROTOCOL_PATH = Path(__file__).parent.parent / "protocol.json"


def seed_panels() -> dict[str, tuple[int, ...]]:
    protocol = json.loads(PROTOCOL_PATH.read_text())
    return {
        role: tuple(int(seed) for seed in seeds)
        for role, seeds in protocol["seed_panels"].items()
    }


def validate_seed_subset(role: str, seeds: tuple[int, ...]) -> None:
    panels = seed_panels()
    if role not in panels:
        raise ValueError(f"unknown seed role: {role}")
    unexpected = sorted(set(seeds) - set(panels[role]))
    if unexpected:
        raise ValueError(f"seeds {unexpected} are not in the frozen {role} panel")
    if len(set(seeds)) != len(seeds):
        raise ValueError("seed lists may not contain duplicates")


def is_complete_panel(role: str, seeds: tuple[int, ...]) -> bool:
    return seeds == seed_panels()[role]
