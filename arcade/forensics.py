"""Death attribution anchored on the emulator life counter.

The naive version -- notice the player sprite vanish, then walk back -- misread
about a quarter of deaths in the reference run, because the sprite persists
through the explosion freeze and vanishes for other reasons too.  Anchoring on
the exact life-loss decision and walking back through the freeze to the last
moving frame gives the decision that actually caused the death.

`explain()` on a policy, if present, is recorded at every step, so failures can
be grouped by the policy's own mode.  That grouping is usually how a failure
class becomes visible at all.
"""

from __future__ import annotations

from collections import Counter as MultiSet
from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

from .contracts import PolicyObservation
from .games import load_game
from .life import DeathWatch, locate_impact
from .object_env import ArtifactEnvironment


@dataclass
class Death:
    episode_seed: int
    death_step: int
    impact_index: int
    impact_step_number: int
    player: Any
    action: Any
    explanation: Mapping[str, Any]
    nearest: list[tuple[str, int, int]]
    trustworthy: bool = True
    animation_frames: int = 0
    frames: list[tuple[int, PolicyObservation]] = field(repr=False, default_factory=list)

    def summary(self) -> str:
        p = self.player
        where = f"({p.x:.0f},{p.y:.0f})" if p else "None"
        mode = self.explanation.get("mode", "-") if self.explanation else "-"
        return (
            f"seed {self.episode_seed} step {self.impact_step_number} "
            f"P={where} act={self.action} mode={mode} near={self.nearest[:3]}"
        )


def _nearest(observation: PolicyObservation, player: str, hostiles: Sequence[str]):
    p = observation.first(player)
    if p is None:
        return []
    rows = [
        (o.category, round(o.x - p.x), round(o.y - p.y))
        for o in observation.objects
        if not o.hud and o.category != player
        and (not hostiles or o.category in hostiles)
    ]
    rows.sort(key=lambda row: abs(row[1]) + abs(row[2]))
    return rows


def collect_deaths(
    game: str,
    policy,
    seed: int,
    *,
    player: str = "Player",
    hostiles: Sequence[str] = (),
    keep_frames: int = 16,
    max_steps: int = 200_000,
) -> tuple[list[Death], dict[str, Any]]:
    history: list[tuple[int, PolicyObservation]] = []
    actions: list[Any] = []
    explanations: list[Mapping[str, Any]] = []
    watch = DeathWatch()
    control_speed = load_game(game).control_speed
    deaths: list[Death] = []
    episode_return = 0.0
    outcome = "guard"
    step = 0
    explain = getattr(policy, "explain", None)
    with ArtifactEnvironment(game, seed=seed) as env:
        observation = env.reset(seed=seed)
        watch.reset(env.telemetry())
        policy.reset()
        for step in range(1, max_steps + 1):
            action = policy.act(observation)
            history.append((step, observation))
            actions.append(action)
            explanations.append(dict(explain()) if explain else {})
            transition = env.step(action)
            episode_return += transition.reward
            if watch.update(env.telemetry()):
                impact = locate_impact(
                    history, len(history) - 1, player=player,
                    control_speed=control_speed,
                )
                index = impact.index
                low = max(0, index - keep_frames)
                deaths.append(
                    Death(
                        episode_seed=seed,
                        death_step=step,
                        impact_index=index,
                        impact_step_number=history[index][0],
                        player=history[index][1].first(player),
                        action=actions[index],
                        explanation=explanations[index],
                        nearest=_nearest(history[index][1], player, hostiles),
                        trustworthy=impact.trustworthy,
                        animation_frames=(
                            impact.absent_frames + impact.frozen_frames
                            + impact.fast_frames
                        ),
                        frames=list(history[low : index + 2]),
                    )
                )
            observation = transition.observation
            if transition.terminated:
                outcome = "terminated"
                break
            if transition.truncated:
                outcome = "truncated"
                break
    return deaths, {
        "seed": seed,
        "return": episode_return,
        "steps": step,
        "outcome": outcome,
        "deaths": len(deaths),
        "history": history,
        "death_indices": [d.impact_index for d in deaths],
    }


def classify(
    deaths: Sequence[Death],
    *,
    contact_radius: int = 40,
    bands: int = 4,
    screen_height: float = 210.0,
) -> dict[str, Any]:
    """Group deaths so the dominant failure class is visible at a glance."""
    by_category: MultiSet[str] = MultiSet()
    by_band: MultiSet[int] = MultiSet()
    by_mode: MultiSet[str] = MultiSet()
    distances: list[int] = []
    unattributed = 0
    untrustworthy = 0
    for death in deaths:
        if death.nearest:
            distances.append(abs(death.nearest[0][1]) + abs(death.nearest[0][2]))
        untrustworthy += not death.trustworthy
        if death.nearest and abs(death.nearest[0][1]) + abs(death.nearest[0][2]) <= contact_radius:
            by_category[death.nearest[0][0]] += 1
        else:
            unattributed += 1
        if death.player is not None:
            by_band[int(death.player.y / screen_height * bands)] += 1
        by_mode[str(death.explanation.get("mode", "-"))] += 1
    return {
        "total": len(deaths),
        "by_nearest_category": dict(by_category),
        "by_screen_band": dict(sorted(by_band.items())),
        "by_policy_mode": dict(by_mode),
        "unattributed": unattributed,
        "untrustworthy_attributions": untrustworthy,
        # How far the nearest object was. 40px over the radius is a motion
        # model or a box; 200px means whatever killed you is not an object.
        "nearest_distance_median": (
            sorted(distances)[len(distances) // 2] if distances else None
        ),
        "note": (
            "A large `unattributed` share means the nearest object was far at "
            "the impact decision: usually a motion-model error, a wrong "
            "collision box, or an off-screen cause. Investigate before tuning."
        ),
    }
