"""Verified death detection.

Two traps make naive death detection wrong, and both silently corrupt every
clone-derived measurement built on top of them:

1. HUD life counters stop being drawn at zero in several games, so counting
   them undercounts deaths.  This module reads the emulator's own life counter
   through `env.telemetry()` instead.
2. After a fatal contact the world freezes for an explosion animation and the
   player sprite keeps being drawn for roughly 8-14 decisions.  A rollout that
   asks "is the player still on screen" therefore reports a dead branch as
   alive.  `DEATH_ANIMATION_SLACK` is the margin every survival test must
   clear.

Measured on Seaquest, a death runs: fatal contact -> the player sprite freezes
in place for ~8 decisions -> the sprite stops being drawn for ~14 more -> only
then does the life counter drop.  So the counter is exact but late, the sprite
is present for part of the animation and absent for the rest, and the rest of
the world keeps moving throughout.  `impact_step` therefore anchors on the life
counter and walks back over the absent run and then the frozen-sprite run,
which lands on the decision that actually caused the death.  Attributing a
death to the counter's own step would name a state ~23 decisions stale, with
every other object long since moved on -- which is how a quarter of deaths in
the reference run ended up unattributable.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Sequence

from .contracts import PolicyObservation


DEATH_ANIMATION_SLACK = 20


def world_signature(observation: PolicyObservation) -> tuple:
    """Everything that moves, ignoring HUD counters that tick during a freeze."""
    return tuple(
        (o.category, o.x, o.y) for o in observation.objects if not o.hud
    )


@dataclass
class DeathWatch:
    """Turns the emulator life counter into exact death events."""

    lives: int | None = None
    deaths: list[int] = field(default_factory=list)

    def reset(self, telemetry) -> None:
        self.lives = telemetry.lives
        self.deaths = []

    def update(self, telemetry) -> bool:
        """Return True on the decision at which a life was just lost."""
        current = telemetry.lives
        if self.lives is None:
            self.lives = current
            return False
        lost = self.lives > current
        self.lives = current
        if lost:
            self.deaths.append(telemetry.episode_step)
        return lost


MAX_FREEZE = 24


@dataclass(frozen=True)
class Impact:
    """Where a death actually happened, and how confident that is."""

    index: int
    absent_frames: int
    frozen_frames: int
    capped: bool

    @property
    def trustworthy(self) -> bool:
        """False when the walk-back may have run into ordinary idling."""
        return not self.capped


def locate_impact(
    history: Sequence[tuple[int, PolicyObservation]],
    death_index: int,
    *,
    player: str = "Player",
    max_freeze: int = MAX_FREEZE,
) -> Impact:
    """Walk back from the life-counter drop to the causal decision.

    Two runs separate them: frames where the player sprite is no longer drawn,
    and before that frames where it is drawn but frozen.  Both are skipped.

    The frozen run is capped, because a policy that legitimately holds still --
    idling, or pinned against a wall -- looks identical to a freeze from
    positions alone.  When the cap bites, `Impact.trustworthy` is False and the
    attribution should not be believed without reading the frames.
    """
    index = min(death_index, len(history) - 1)
    absent = 0
    while index > 0 and history[index][1].first(player) is None:
        absent += 1
        index -= 1
    frozen = 0
    while index > 0 and frozen < max_freeze:
        current = history[index][1].first(player)
        previous = history[index - 1][1].first(player)
        if current is None or previous is None:
            break
        if (current.x, current.y) != (previous.x, previous.y):
            break
        frozen += 1
        index -= 1
    return Impact(index, absent, frozen, capped=frozen >= max_freeze)


def impact_step(
    history: Sequence[tuple[int, PolicyObservation]],
    death_index: int,
    **kwargs,
) -> int:
    """Index of the causal decision; see `locate_impact` for the detail."""
    return locate_impact(history, death_index, **kwargs).index


def survives(
    env,
    snapshot,
    actions: Sequence[int | str],
    horizon: int | None = None,
    *,
    filler: int | str = "NOOP",
) -> bool:
    """Does this action sequence keep the player alive, freeze included?

    Restores `snapshot`, plays `actions` (padded with `filler`), and runs on for
    `DEATH_ANIMATION_SLACK` further decisions so a fatal contact inside the
    sequence cannot hide behind the explosion animation.
    """
    env.restore_state(snapshot)
    lives_before = env.telemetry().lives
    total = (horizon or len(actions)) + DEATH_ANIMATION_SLACK
    for index in range(total):
        action = actions[index] if index < len(actions) else filler
        transition = env.step(action)
        if env.telemetry().lives < lives_before:
            return False
        if transition.terminated or transition.truncated:
            return False
    return True


def survival_horizon(
    env,
    snapshot,
    policy_action: Callable[[PolicyObservation], int | str],
    limit: int = 120,
) -> int:
    """How many decisions this driver survives from the snapshot, capped."""
    observation = env.restore_state(snapshot)
    lives_before = env.telemetry().lives
    for step in range(1, limit + 1):
        transition = env.step(policy_action(observation))
        observation = transition.observation
        if env.telemetry().lives < lives_before:
            return step
        if transition.terminated or transition.truncated:
            return step
    return limit
