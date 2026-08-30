"""Public-observation-only helpers for clone-free Venture artifacts."""

from __future__ import annotations

import math
import random
from collections import Counter
from typing import Any, Mapping


DIRECTIONS = (
    "UP",
    "RIGHT",
    "LEFT",
    "DOWN",
    "UPRIGHT",
    "UPLEFT",
    "DOWNRIGHT",
    "DOWNLEFT",
)

VECTORS = {
    "UP": (0.0, -1.0),
    "RIGHT": (1.0, 0.0),
    "DOWN": (0.0, 1.0),
    "LEFT": (-1.0, 0.0),
    "UPRIGHT": (0.707, -0.707),
    "DOWNRIGHT": (0.707, 0.707),
    "DOWNLEFT": (-0.707, 0.707),
    "UPLEFT": (-0.707, -0.707),
}

COLLECTABLE_SUFFIX = "_Collectable"
ENEMIES = {
    "Goblin",
    "Serpant",
    "Skeleton",
    "TwoHeaded",
    "Troll",
    "Dragon",
    "Spider",
    "Hallmonsters",
}


def active_tracks(belief: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    return [
        track
        for track in belief.get("tracks", ())
        if int(track.get("missed_steps", 0)) == 0
    ]


def center(track: Mapping[str, Any]) -> tuple[float, float]:
    return (
        float(track["x"]) + float(track.get("width", 0.0)) / 2.0,
        float(track["y"]) + float(track.get("height", 0.0)) / 2.0,
    )


def player_track(belief: Mapping[str, Any]) -> Mapping[str, Any] | None:
    players = [
        track for track in active_tracks(belief)
        if track.get("category") == "Player"
    ]
    return min(players, key=lambda item: int(item.get("track_id", 0)), default=None)


def action_toward(
    source: tuple[float, float],
    target: tuple[float, float],
    *,
    fire: bool,
    tolerance: float = 3.0,
) -> str:
    dx = target[0] - source[0]
    dy = target[1] - source[1]
    vertical = "DOWN" if dy > tolerance else "UP" if dy < -tolerance else ""
    horizontal = "RIGHT" if dx > tolerance else "LEFT" if dx < -tolerance else ""
    action = vertical + horizontal or "NOOP"
    if fire and action != "NOOP":
        action += "FIRE"
    return action


def room_signature(tracks: list[Mapping[str, Any]]) -> str:
    categories = sorted({str(track.get("category")) for track in tracks})
    collectable = next(
        (category for category in categories if category.endswith(COLLECTABLE_SUFFIX)),
        "spent",
    )
    enemies = ",".join(category for category in categories if category in ENEMIES)
    return f"{collectable}|{enemies}"


class SnapshotPolicy:
    """A deliberately memoryless controller over the current object snapshot."""

    def reset(self) -> None:
        pass

    def act(self, belief: Mapping[str, Any]) -> str:
        tracks = active_tracks(belief)
        player = player_track(belief)
        if player is None:
            return "NOOP"
        pxy = center(player)
        treasures = [
            track for track in tracks
            if str(track.get("category", "")).endswith(COLLECTABLE_SUFFIX)
        ]
        if treasures:
            target = min(
                treasures,
                key=lambda item: math.dist(pxy, center(item)),
            )
            return action_toward(pxy, center(target), fire=True)
        if any(track.get("category") == "Hallmonsters" for track in tracks):
            # A fixed vector field has no memory with which to detect walls.
            return "UPRIGHT"
        return "DOWNLEFTFIRE"


class TemporalPolicy:
    """Small temporal controller with exploration and room-entry memory."""

    def __init__(self, *, risk_aware: bool = False) -> None:
        self.risk_aware = risk_aware
        self.reset()

    def reset(self) -> None:
        self.rng = random.Random(1)
        self.action = "NOOP"
        self.hold = 0
        self.last_xy: tuple[float, float] | None = None
        self.stalled = 0
        self.in_hall = True
        self.room_entry: tuple[float, float] | None = None
        self.had_treasure = False
        self.visits: Counter[tuple[int, int]] = Counter()
        self.last_life: float | None = None
        self.recovery = 0

    def act(self, belief: Mapping[str, Any]) -> str:
        tracks = active_tracks(belief)
        player = player_track(belief)
        if player is None:
            return "NOOP"
        pxy = center(player)
        life = next((
            float(track["value"])
            for track in tracks
            if track.get("category") == "Life" and track.get("value") is not None
        ), None)
        if life is not None and self.last_life is not None and life < self.last_life:
            self.recovery = 10
        self.last_life = life
        if self.recovery:
            self.recovery -= 1
            self.last_xy = pxy
            return "NOOP" if self.recovery > 2 else "FIRE"

        moved = self.last_xy is None or math.dist(pxy, self.last_xy) > 0.5
        self.stalled = 0 if moved else self.stalled + 1
        self.last_xy = pxy
        self.visits[(round(pxy[0] / 8), round(pxy[1] / 8))] += 1

        hall = any(track.get("category") == "Hallmonsters" for track in tracks)
        treasures = [
            track for track in tracks
            if str(track.get("category", "")).endswith(COLLECTABLE_SUFFIX)
        ]
        if not hall and self.in_hall:
            self.room_entry = pxy
            self.had_treasure = bool(treasures)
            self.hold = 0
        elif hall and not self.in_hall:
            self.room_entry = None
            self.had_treasure = False
            self.hold = 0
        self.in_hall = hall

        if hall:
            return self._hall_action(pxy, tracks)

        target = (
            center(min(treasures, key=lambda item: math.dist(pxy, center(item))))
            if treasures
            else self.room_entry
        )
        if target is None:
            return "DOWNFIRE"
        if self.risk_aware:
            return self._risk_aware_action(pxy, target, tracks)
        return action_toward(pxy, target, fire=True)

    def _hall_action(
        self,
        pxy: tuple[float, float],
        tracks: list[Mapping[str, Any]],
    ) -> str:
        if self.hold <= 0:
            self.action = self.rng.choice(DIRECTIONS)
            self.hold = 8
        self.hold -= 1
        return self.action

    def _risk_aware_action(
        self,
        pxy: tuple[float, float],
        target: tuple[float, float],
        tracks: list[Mapping[str, Any]],
    ) -> str:
        enemies = [
            center(track) for track in tracks
            if track.get("category") in ENEMIES
            and track.get("category") != "Hallmonsters"
        ]
        current_distance = math.dist(pxy, target)
        scored: list[tuple[float, str]] = []
        for index, action in enumerate(DIRECTIONS):
            dx, dy = VECTORS[action]
            next_xy = (pxy[0] + 5.0 * dx, pxy[1] + 5.0 * dy)
            lookahead_xy = (pxy[0] + 24.0 * dx, pxy[1] + 24.0 * dy)
            progress = current_distance - math.dist(next_xy, target)
            clearance = min(
                (math.dist(lookahead_xy, enemy) for enemy in enemies),
                default=99.0,
            )
            risk = max(0.0, 22.0 - clearance) * 1.5
            revisit = self.visits[
                (round(next_xy[0] / 8), round(next_xy[1] / 8))
            ]
            stall_penalty = 12.0 if self.stalled >= 3 and action == self.action else 0.0
            scored.append((progress - risk - 0.15 * revisit - stall_penalty - index * 1e-4, action))
        self.action = max(scored)[1]
        return self.action + "FIRE"


def make_feature_vector(belief: Mapping[str, Any]) -> list[float]:
    """Compact object/temporal features shared by teacher and student."""
    tracks = active_tracks(belief)
    player = player_track(belief)
    if player is None:
        return [0.0] * 24
    px, py = center(player)
    treasures = [
        track for track in tracks
        if str(track.get("category", "")).endswith(COLLECTABLE_SUFFIX)
    ]
    enemies = [track for track in tracks if track.get("category") in ENEMIES]
    target = min(treasures, key=lambda item: math.dist((px, py), center(item)), default=None)
    enemy = min(enemies, key=lambda item: math.dist((px, py), center(item)), default=None)
    tx, ty = center(target) if target is not None else (px, py)
    ex, ey = center(enemy) if enemy is not None else (px, py)
    effect = belief.get("action_effect_belief", {})
    requested = str(belief.get("requested_action") or "NOOP").replace("FIRE", "")
    requested_index = ["NOOP", *DIRECTIONS].index(requested) if requested in ("NOOP", *DIRECTIONS) else 0
    categories = Counter(str(track.get("category")) for track in tracks)
    life = next((
        float(track["value"])
        for track in tracks
        if track.get("category") == "Life" and track.get("value") is not None
    ), 0.0)
    return [
        px / 160.0,
        py / 210.0,
        float(player.get("vx", 0.0)) / 4.0,
        float(player.get("vy", 0.0)) / 4.0,
        float(any(track.get("category") == "Hallmonsters" for track in tracks)),
        float(target is not None),
        (tx - px) / 160.0,
        (ty - py) / 210.0,
        (ex - px) / 160.0,
        (ey - py) / 210.0,
        min(1.0, math.dist((px, py), (ex, ey)) / 100.0),
        min(1.0, len(enemies) / 8.0),
        life / 4.0,
        float(effect.get("requested_effect", 0.0)),
        float(effect.get("previous_effect", 0.0)),
        float(effect.get("blocked_or_ambiguous", effect.get("ambiguous", 0.0))),
        requested_index / 8.0,
        min(1.0, int(belief.get("episode_step", 0)) / 27000.0),
        min(1.0, categories["Shot"] / 3.0),
        min(1.0, categories["Goblin"] / 4.0),
        min(1.0, categories["Skeleton"] / 4.0),
        min(1.0, categories["Dragon"] / 4.0),
        min(1.0, categories["Spider"] / 4.0),
        min(1.0, categories["Wall"] / 8.0),
    ]

POLICY_MANIFEST = {"imported": True, "grounded": False}


class VentureRiskAwarePolicy:
    """Adapter from PolicyObservation to the historical public belief shape."""

    def __init__(self) -> None:
        self.controller = TemporalPolicy(risk_aware=True)
        self.previous_action = "NOOP"

    def reset(self) -> None:
        self.controller.reset()
        self.previous_action = "NOOP"

    def act(self, observation) -> str:
        tracks = [
            {
                "track_id": index,
                "category": obj.category,
                "x": obj.x,
                "y": obj.y,
                "width": obj.width,
                "height": obj.height,
                "vx": 0.0,
                "vy": 0.0,
                "missed_steps": 0,
                "confidence": 1.0,
                "hud": obj.hud,
                "orientation": obj.orientation,
                "value": obj.value,
            }
            for index, obj in enumerate(observation.objects)
        ]
        belief = {
            "episode_step": observation.episode_step,
            "tracks": tracks,
            "requested_action": self.previous_action,
            "previous_requested_action": self.previous_action,
            "action_effect_belief": {"blocked_or_ambiguous": 1.0},
        }
        action = self.controller.act(belief)
        self.previous_action = action
        return action


def make_policy() -> VentureRiskAwarePolicy:
    return VentureRiskAwarePolicy()
