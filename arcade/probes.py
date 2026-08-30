"""The science API: instruments for falsifying a world model.

Clone/restore is most valuable here, as a *measurement* device, not as a
planner.  In the reference Seaquest run every large policy gain traced to a
rule the agent did not know, and each rule was established by one of these
primitives.  Reach for a probe before reaching for a policy edit.

Everything in this module is diagnosis-only.  Nothing here may appear in a
reported artifact; `arcade.audit` enforces that.
"""

from __future__ import annotations

import random
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Mapping, Sequence

from .contracts import ObjectObservation, PolicyObservation
from .infrastructure.backend import ACTION_MEANINGS
from .life import DEATH_ANIMATION_SLACK, survives
from .object_env import ProbeEnvironment

MOVEMENT_ACTIONS = (
    "NOOP", "UP", "DOWN", "LEFT", "RIGHT",
    "UPLEFT", "UPRIGHT", "DOWNLEFT", "DOWNRIGHT",
)
Predicate = Callable[[PolicyObservation], bool]
Driver = Callable[[PolicyObservation], "int | str"]


@dataclass
class ActionEffect:
    """Net displacement of the player from holding `action` for `repeat` steps."""

    action: str
    dx: float
    dy: float
    dx_vs_noop: float
    dy_vs_noop: float
    orientation: Any
    new_categories: tuple[str, ...]
    reward: float

    @property
    def controls(self) -> bool:
        """Does this action do anything the world would not have done anyway?"""
        return (self.dx_vs_noop, self.dy_vs_noop) != (0.0, 0.0)


@dataclass
class HitboxScan:
    """Which rows (or columns) of the player are lethal against `category`."""

    category: str
    axis: str
    lethal: list[float] = field(default_factory=list)
    safe: list[float] = field(default_factory=list)
    inconclusive: list[float] = field(default_factory=list)

    def summary(self) -> str:
        return (
            f"{self.category} along {self.axis}: "
            f"lethal={sorted(self.lethal)} safe={sorted(self.safe)} "
            f"inconclusive={sorted(self.inconclusive)}"
        )


class Probe:
    """A clone-backed experiment driver over one game.

    `sticky` defaults to the game's protocol value.  Setting it to 0.0 isolates
    dynamics for pure mechanics questions -- legitimate for *diagnosis*, never
    for measuring a policy.  Every probe records the value it ran under so a
    deterministic finding is never quietly reported as a sticky one.
    """

    def __init__(
        self,
        game: str,
        *,
        seed: int = 0,
        sticky: float | None = None,
        player: str = "Player",
    ) -> None:
        self.game = game
        self.seed = seed
        self.player_category = player
        self.env = ProbeEnvironment(game, seed=seed, repeat_action_probability=sticky)
        self.sticky = self.env.repeat_action_probability
        self.deterministic = self.sticky == 0.0
        self.observation = self.env.reset(seed=seed)
        self.marks: dict[str, Any] = {}

    # ------------------------------------------------------------- plumbing
    def close(self) -> None:
        self.env.close()

    def __enter__(self):
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def player(self, observation: PolicyObservation | None = None):
        return (observation or self.observation).first(self.player_category)

    def step(self, action: int | str):
        transition = self.env.step(action)
        self.observation = transition.observation
        return transition

    def mark(self, name: str):
        """Save a named checkpoint you can return to all session long."""
        snapshot = self.env.clone_state(label=name)
        self.marks[name] = snapshot
        return snapshot

    def restore(self, snapshot_or_name):
        snapshot = (
            self.marks[snapshot_or_name]
            if isinstance(snapshot_or_name, str)
            else snapshot_or_name
        )
        self.observation = self.env.restore_state(snapshot)
        return self.observation

    # -------------------------------------------------------- reaching states
    def advance(self, steps: int, action: int | str = "NOOP"):
        for _ in range(steps):
            transition = self.step(action)
            if transition.terminated or transition.truncated:
                break
        return self.observation

    def find_state(
        self,
        predicate: Predicate,
        *,
        max_steps: int = 3000,
        driver: Driver | None = None,
        label: str = "found",
    ):
        """Advance until `predicate` holds; return a checkpoint or None.

        `driver` lets a policy carry the probe into states idling cannot reach.
        """
        for _ in range(max_steps):
            if predicate(self.observation):
                return self.mark(label)
            action = driver(self.observation) if driver else "NOOP"
            transition = self.step(action)
            if transition.terminated:
                return None
        return None

    def drive_to(
        self,
        x: float,
        y: float,
        *,
        max_steps: int = 60,
        tolerance: float = 2.0,
    ) -> bool:
        """Steer the player onto a target cell with axis-aligned primitives."""
        for _ in range(max_steps):
            p = self.player()
            if p is None:
                return False
            if abs(p.x - x) <= tolerance and abs(p.y - y) <= tolerance:
                return True
            vertical = "DOWN" if p.y < y - tolerance else ("UP" if p.y > y + tolerance else "")
            horizontal = "RIGHT" if p.x < x - tolerance else ("LEFT" if p.x > x + tolerance else "")
            transition = self.step((vertical + horizontal) or "NOOP")
            if transition.terminated:
                return False
        return False

    # ------------------------------------------------------------ experiments
    def branch(
        self,
        snapshot,
        sequences: Mapping[str, Sequence[int | str]],
        *,
        horizon: int | None = None,
    ) -> dict[str, dict[str, Any]]:
        """Run several action sequences from one state and compare outcomes."""
        results = {}
        for name, actions in sequences.items():
            self.restore(snapshot)
            lives_before = self.env.telemetry().lives
            reward = 0.0
            steps = 0
            terminated = False
            for index in range(horizon or len(actions)):
                action = actions[index] if index < len(actions) else "NOOP"
                transition = self.step(action)
                reward += transition.reward
                steps += 1
                if transition.terminated or transition.truncated:
                    terminated = True
                    break
            results[name] = {
                "reward": reward,
                "steps": steps,
                "died": self.env.telemetry().lives < lives_before,
                "terminated": terminated,
                "player": self.player(),
            }
        self.restore(snapshot)
        return results

    def survives(self, snapshot, actions, horizon: int | None = None) -> bool:
        alive = survives(self.env, snapshot, actions, horizon)
        self.restore(snapshot)
        return alive

    def action_effects(self, snapshot=None, *, repeat: int = 1) -> list[ActionEffect]:
        """Hold every action from one state: the movement grid, exposed.

        Normally the first probe worth running in a new game.  It gives the
        per-decision displacement, which primitives are aliases, whether
        diagonals move on both axes, and what firing spawns.

        `repeat` matters more than it looks.  In a game with gravity, jump arcs
        or walk animations, a single decision moves the avatar not at all and
        the whole table reads as zeros; hold for 4-8 decisions and the real
        kinematics appear.  Compare `repeat=1` against `repeat=8` before
        concluding anything about a new game's controls.

        Read `dx_vs_noop` / `dy_vs_noop`, not `dx` / `dy`.  Under gravity the
        avatar falls whatever you press, so the absolute column credits every
        action with motion it did not cause; `controls` subtracts the baseline.

        Call `wait_for_control()` first.  Every game measured here ignores input
        during its opening animation, and probing inside that window reports a
        world with no controls at all.
        """
        snapshot = snapshot or self.mark("_effects")
        before = self.restore(snapshot)
        p0 = self.player(before)
        seen_before = {o.category for o in before.objects}
        baseline = self._hold(snapshot, "NOOP", repeat)
        base_dx = (baseline.x - p0.x) if (p0 and baseline) else 0.0
        base_dy = (baseline.y - p0.y) if (p0 and baseline) else 0.0
        effects = []
        for action in ACTION_MEANINGS:
            self.restore(snapshot)
            reward = 0.0
            observation = before
            for _ in range(repeat):
                transition = self.step(action)
                reward += transition.reward
                observation = transition.observation
                if transition.terminated:
                    break
            p1 = self.player(observation)
            after = {o.category for o in observation.objects}
            dx = (p1.x - p0.x) if (p0 and p1) else float("nan")
            dy = (p1.y - p0.y) if (p0 and p1) else float("nan")
            effects.append(
                ActionEffect(
                    action=action,
                    dx=dx,
                    dy=dy,
                    dx_vs_noop=dx - base_dx,
                    dy_vs_noop=dy - base_dy,
                    orientation=p1.orientation if p1 else None,
                    new_categories=tuple(sorted(after - seen_before)),
                    reward=reward,
                )
            )
        self.restore(snapshot)
        return effects

    def _hold(self, snapshot, action, repeat):
        self.restore(snapshot)
        observation = self.observation
        for _ in range(repeat):
            transition = self.step(action)
            observation = transition.observation
            if transition.terminated:
                break
        return self.player(observation)

    def wait_for_control(
        self,
        *,
        max_steps: int = 600,
        stride: int = 5,
        hold: int = 6,
        action: str = "RIGHT",
    ) -> int | None:
        """Advance until the avatar actually responds to input; return the step.

        Most games ignore the joystick through an opening animation -- 35
        decisions in Kangaroo, 26 in Seaquest while the tank fills, 11 in
        Frostbite, none in Bank Heist.  Probing inside that window reports a
        world with no controls, which is a convincing way to start with a
        wrong model.
        """
        for step in range(0, max_steps, stride):
            snapshot = self.mark("_control")
            idle = self._hold(snapshot, "NOOP", hold)
            driven = self._hold(snapshot, action, hold)
            self.restore(snapshot)
            if idle and driven and (idle.x, idle.y) != (driven.x, driven.y):
                return step
            for _ in range(stride):
                if self.step("NOOP").terminated:
                    return None
        return None

    def hitbox_scan(
        self,
        snapshot,
        category: str,
        *,
        rows: Iterable[float],
        column_offset: float = -45.0,
        settle: int = 40,
        watch: int = 70,
    ) -> HitboxScan:
        """Park the player on each row in a hostile's path and see what kills.

        OCAtari boxes are drawn from sprite extents and are not always the
        collision boxes.  In the reference run one category's reported height
        overstated its lethal rows by nearly half, which silently blocked the
        planner out of a whole band of the screen.  Scan before trusting a box.
        """
        scan = HitboxScan(category=category, axis="player_y")
        for row in rows:
            self.restore(snapshot)
            target = [o for o in self.observation.of(category)]
            if not target:
                scan.inconclusive.append(row)
                continue
            anchor = target[0]
            placed = self.drive_to(
                max(0.0, anchor.x + column_offset), row, max_steps=settle
            )
            if not placed or self.player() is None:
                scan.inconclusive.append(row)
                continue
            actual = self.player().y
            lives_before = self.env.telemetry().lives
            died = False
            for _ in range(watch):
                transition = self.step("NOOP")
                if self.env.telemetry().lives < lives_before:
                    died = True
                    break
                if transition.terminated:
                    break
            (scan.lethal if died else scan.safe).append(actual)
        self.restore(snapshot)
        return scan

    def escapability(
        self,
        snapshots: Sequence[Any],
        *,
        trials: int = 120,
        depth: int = 6,
        horizon: int = 26,
        rng: random.Random | None = None,
    ) -> list[dict[str, Any]]:
        """From how far back was a failure still avoidable?

        Random short sequences from progressively earlier checkpoints.  If a
        death is escapable two decisions out, the defect is in per-step action
        choice; if it is only escapable thirty out, the defect is in the plan.
        """
        rng = rng or random.Random(20240607)
        report = []
        for snapshot in snapshots:
            found = None
            for _ in range(trials):
                sequence = [rng.choice(ACTION_MEANINGS) for _ in range(depth)]
                if self.survives(snapshot, sequence, horizon):
                    found = sequence
                    break
            report.append(
                {
                    "label": getattr(snapshot, "label", ""),
                    "escapable": found is not None,
                    "escape": found,
                }
            )
        return report

    def primitive_survival(self, snapshot, horizon: int = 20) -> dict[str, bool]:
        """Ground truth for 'which primitive survives from here'.

        Compare this against whatever your policy believes.  In the reference
        run this comparison exposed both failure directions: a safety model
        that called every primitive unsafe while three survived, and one that
        called moves safe that were not.
        """
        return {
            action: self.survives(snapshot, [action] * horizon, horizon)
            for action in MOVEMENT_ACTIONS
        }


def collision_envelope(
    episodes: Iterable[Sequence[tuple[int, PolicyObservation]]],
    *,
    player: str = "Player",
    death_indices: Iterable[Sequence[int]] | None = None,
) -> dict[str, dict[str, Any]]:
    """Bound each category's lethal relative offsets from survived frames.

    Every frame the player demonstrably survives is a witness that the offsets
    on it are *not* lethal.  The gap in the observed distribution bounds the
    true collision box far more cheaply than scanning every category actively.
    Frames inside a death animation must be excluded, which is why this takes
    death indices rather than guessing from sprite presence.
    """
    survived_dy: dict[str, set[int]] = defaultdict(set)
    survived_dx: dict[str, set[int]] = defaultdict(set)
    full_overlap: dict[str, list[tuple[int, int]]] = defaultdict(list)
    death_lists = list(death_indices) if death_indices is not None else None
    for episode_index, frames in enumerate(episodes):
        banned = set()
        if death_lists is not None:
            for death in death_lists[episode_index]:
                banned.update(range(death - DEATH_ANIMATION_SLACK, death + 2))
        for index, (_, observation) in enumerate(frames):
            if index in banned or index + DEATH_ANIMATION_SLACK >= len(frames):
                continue
            p = observation.first(player)
            if p is None:
                continue
            for o in observation.objects:
                if o.hud or o.category == player:
                    continue
                overlap_x = p.x <= o.x + o.width and o.x <= p.x + p.width
                overlap_y = p.y <= o.y + o.height and o.y <= p.y + p.height
                if overlap_x:
                    survived_dy[o.category].add(round(o.y - p.y))
                if overlap_y:
                    survived_dx[o.category].add(round(o.x - p.x))
                if overlap_x and overlap_y:
                    full_overlap[o.category].append(
                        (round(o.x - p.x), round(o.y - p.y))
                    )
    report = {}
    for category in sorted(set(survived_dy) | set(survived_dx)):
        dys = sorted(survived_dy.get(category, ()))
        dxs = sorted(survived_dx.get(category, ()))
        above = [v for v in dys if v < 0]
        below = [v for v in dys if v > 0]
        report[category] = {
            "closest_survived_above": max(above) if above else None,
            "closest_survived_below": min(below) if below else None,
            "survived_dx_left": max([v for v in dxs if v < 0], default=None),
            "survived_dx_right": min([v for v in dxs if v > 0], default=None),
            "full_overlap_survivals": len(full_overlap.get(category, ())),
            "note": (
                "full_overlap_survivals > 0 means the reported box is not the "
                "collision box; scan it with Probe.hitbox_scan"
            ),
        }
    return report
