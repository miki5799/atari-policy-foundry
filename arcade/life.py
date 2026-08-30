"""Verified death detection.

Two traps make naive death detection wrong, and both silently corrupt every
clone-derived measurement built on top of them:

1. HUD life counters stop being drawn at zero in several games, so counting
   them undercounts deaths.  This module reads the emulator's own life counter
   through `env.telemetry()` instead.
2. After a fatal contact the life counter does not drop for many decisions,
   while the player sprite freezes, vanishes, or simply carries on being
   drawn.  A rollout shorter than that lag reports a dead branch as alive.
   `DEATH_ANIMATION_SLACK` is the margin every survival test must clear, and
   it is game-specific: 23 decisions in Seaquest, 30 in Frostbite.  An
   environment can narrow it with `death_animation_slack` in its `game.json`;
   `arcade.newenv --check` measures what the game actually does.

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

The walk-back only works when there is an animation to walk back over.  In
Frostbite the last life is the exception: the episode ends before the sprite is
removed, so nothing freezes and nothing vanishes, and the walk-back lands on the
counter's own step -- measured at 7 decisions after the point of no return.
`Impact.animated` reports whether the walk-back crossed anything at all, and an
unanimated attribution is not trustworthy: it is the counter's step, not a
located impact.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Sequence

from .contracts import PolicyObservation


# Safe for every environment measured so far (Frostbite is the longest, at
# 30).  An environment may narrow it in its `game.json`.
DEATH_ANIMATION_SLACK = 40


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
    def animated(self) -> bool:
        """Did the walk-back cross a freeze or an absence at all?"""
        return self.absent_frames + self.frozen_frames > 0

    @property
    def trustworthy(self) -> bool:
        """False when the walk-back had nothing to go on, or may be idling.

        Without an animation to cross, `index` is just the decision the life
        counter dropped on, which in every game measured here is several
        decisions after the cause.
        """
        return not self.capped and self.animated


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
    the environment's death-animation slack so a fatal contact inside the
    sequence cannot hide behind the animation.
    """
    env.restore_state(snapshot)
    lives_before = env.telemetry().lives
    total = (horizon or len(actions)) + _slack(env)
    for index in range(total):
        action = actions[index] if index < len(actions) else filler
        transition = env.step(action)
        if env.telemetry().lives < lives_before:
            return False
        if transition.terminated or transition.truncated:
            return False
    return True


def _slack(env) -> int:
    """The environment's death-animation slack, or the safe default."""
    config = getattr(env, "config", None)
    return getattr(config, "death_animation_slack", None) or DEATH_ANIMATION_SLACK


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
