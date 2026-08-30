"""Timing-grounded H.E.R.O. capability frontier.

The historical artifact used public pixels (which it did not inspect) plus the
previous public reward.  The monorepo artifact API supplies only the current
object observation, so this port derives the same rescue event from the visible
Score HUD value.  Route timings and actions are otherwise unchanged.

Original evidence: five sticky validation seeds all returned 14,810.  This
interface port is deliberately unvalidated and must not inherit that score.
"""

from __future__ import annotations


POLICY_MANIFEST = {"imported": True, "grounded": True}


class RewardSynchronizedMacro:
    def reset(self) -> None:
        self.phase = "route"
        self.phase_step = 0
        self.segment = 0
        self.level = 1
        self.last_score = None

    @staticmethod
    def _score(observation):
        score = observation.first("Score")
        return None if score is None or score.value is None else float(score.value)

    def act(self, observation) -> str:
        score = self._score(observation)
        delta = (
            0.0
            if score is None or self.last_score is None
            else score - self.last_score
        )
        if score is not None:
            self.last_score = score

        # A miner pays at least 1,000 before the slower resource-bonus count.
        if delta >= 1_000 and self.phase != "bonus":
            self.phase = "bonus"
            self.phase_step = 0

        if self.phase == "bonus":
            action = "NOOP"
            self.phase_step += 1
            if self.phase_step >= 70:
                self.level += 1
                self.phase = "route"
                self.phase_step = 0
                self.segment = 0
            return action

        route = self._route()
        action, duration = route[self.segment]
        self.phase_step += 1
        if self.phase_step >= duration:
            self.segment = min(self.segment + 1, len(route) - 1)
            self.phase_step = 0
        return action

    def _route(self):
        if self.level == 1:
            return (("RIGHTFIRE", 200), ("LEFTFIRE", 10_000))
        if self.level == 2:
            return (
                ("RIGHTFIRE", 170),
                ("UPLEFTFIRE", 30),
                ("RIGHTFIRE", 13),
                ("LEFTFIRE", 140),
                ("RIGHTFIRE", 8),
                ("RIGHTFIRE", 10_000),
            )
        if self.level == 3:
            return (
                ("RIGHTFIRE", 150),
                ("DOWN", 1),
                ("LEFTFIRE", 30),
                ("NOOP", 40),
                ("RIGHTFIRE", 250),
                ("UPLEFTFIRE", 160),
                ("NOOP", 50),
                ("RIGHTFIRE", 50),
                ("LEFTFIRE", 10_000),
            )
        if self.level == 4:
            return (
                ("RIGHTFIRE", 200),
                ("LEFTFIRE", 5),
                ("DOWN", 1),
                ("RIGHTFIRE", 30),
                ("NOOP", 40),
                ("LEFTFIRE", 300),
                ("RIGHTFIRE", 10_000),
            )
        if self.level == 5:
            return (
                ("RIGHTFIRE", 150),
                ("DOWN", 1),
                ("LEFTFIRE", 30),
                ("UPLEFTFIRE", 40),
                ("RIGHTFIRE", 18),
                ("UPLEFTFIRE", 40),
                ("RIGHTFIRE", 10),
                ("FIRE", 10_000),
            )
        return (
            ("RIGHTFIRE", 200),
            ("LEFTFIRE", 300),
            ("NOOP", 100),
            ("UPLEFTFIRE", 300),
            ("UPRIGHTFIRE", 10_000),
        )


def make_policy() -> RewardSynchronizedMacro:
    policy = RewardSynchronizedMacro()
    policy.reset()
    return policy
