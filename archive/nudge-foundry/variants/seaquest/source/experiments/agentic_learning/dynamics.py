"""Online action dynamics and posterior inference for sticky actions."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping

from .types import ActionBelief


MOTION_VECTORS: dict[str, tuple[float, float]] = {
    "NOOP": (0.0, 0.0),
    "FIRE": (0.0, 0.0),
    "UP": (0.0, -1.0),
    "RIGHT": (1.0, 0.0),
    "LEFT": (-1.0, 0.0),
    "DOWN": (0.0, 1.0),
    "UPRIGHT": (1.0, -1.0),
    "UPLEFT": (-1.0, -1.0),
    "DOWNRIGHT": (1.0, 1.0),
    "DOWNLEFT": (-1.0, 1.0),
}


def motion_action(action: str | None) -> str:
    if action is None:
        return "NOOP"
    return action.upper().replace("FIRE", "") or "NOOP"


@dataclass
class EffectStats:
    count: float = 0.0
    mean_x: float = 0.0
    mean_y: float = 0.0
    m2_x: float = 0.0
    m2_y: float = 0.0

    def update(self, dx: float, dy: float, weight: float = 1.0) -> None:
        if weight <= 0:
            return
        new_count = self.count + weight
        delta_x = dx - self.mean_x
        delta_y = dy - self.mean_y
        self.mean_x += weight * delta_x / new_count
        self.mean_y += weight * delta_y / new_count
        self.m2_x += weight * delta_x * (dx - self.mean_x)
        self.m2_y += weight * delta_y * (dy - self.mean_y)
        self.count = new_count

    @property
    def variance_x(self) -> float:
        return max(1.0, self.m2_x / max(1.0, self.count - 1.0))

    @property
    def variance_y(self) -> float:
        return max(1.0, self.m2_y / max(1.0, self.count - 1.0))


class ActionEffectModel:
    """Weighted empirical displacement model with broad directional priors."""

    def __init__(self, *, prior_scale: float = 4.0, prior_variance: float = 36.0) -> None:
        self.prior_scale = prior_scale
        self.prior_variance = prior_variance
        self._stats: dict[str, EffectStats] = {}

    def reset(self) -> None:
        self._stats.clear()

    def estimate(self, action: str | None) -> tuple[float, float, float, float]:
        name = motion_action(action)
        vector = MOTION_VECTORS.get(name, (0.0, 0.0))
        stats = self._stats.get(name)
        if stats is None or stats.count < 2.0:
            return (
                vector[0] * self.prior_scale,
                vector[1] * self.prior_scale,
                self.prior_variance,
                self.prior_variance,
            )
        confidence = min(1.0, stats.count / 12.0)
        prior_x = vector[0] * self.prior_scale
        prior_y = vector[1] * self.prior_scale
        return (
            confidence * stats.mean_x + (1.0 - confidence) * prior_x,
            confidence * stats.mean_y + (1.0 - confidence) * prior_y,
            max(1.0, stats.variance_x + (1.0 - confidence) * self.prior_variance),
            max(1.0, stats.variance_y + (1.0 - confidence) * self.prior_variance),
        )

    def update(self, action: str | None, dx: float, dy: float, *, weight: float) -> None:
        name = motion_action(action)
        self._stats.setdefault(name, EffectStats()).update(dx, dy, weight)

    def snapshot(self) -> dict[str, Mapping[str, float]]:
        return {
            action: {
                "count": stats.count,
                "mean_x": stats.mean_x,
                "mean_y": stats.mean_y,
                "variance_x": stats.variance_x,
                "variance_y": stats.variance_y,
            }
            for action, stats in sorted(self._stats.items())
        }


class StickyActionEstimator:
    """Infer execution and visible effect without seeing realized actions.

    Standard sticky dynamics imply a prefix of repeated previous frames before
    the requested action first executes.  Execution and visible motion source
    are separate latent variables: an action can execute while being blocked,
    and observed displacement can instead be action-independent.  This avoids
    turning a boundary collision into false certainty that sticky carry-over
    occurred.
    """

    def __init__(
        self,
        *,
        frameskip: int = 4,
        repeat_action_probability: float = 0.25,
        dynamics: ActionEffectModel | None = None,
    ) -> None:
        if frameskip < 1:
            raise ValueError("frameskip must be positive")
        if not 0.0 <= repeat_action_probability < 1.0:
            raise ValueError("repeat_action_probability must be in [0, 1)")
        self.frameskip = frameskip
        self.repeat_action_probability = repeat_action_probability
        self.dynamics = dynamics or ActionEffectModel()
        self._carry_posterior: dict[str, float] = {"NOOP": 1.0}
        self._carry_initialized = False

    def reset(self) -> None:
        self.dynamics.reset()
        self._carry_posterior = {"NOOP": 1.0}
        self._carry_initialized = False

    def infer(
        self,
        *,
        dx: float | None,
        dy: float | None,
        requested_action: str | None,
        previous_action: str | None,
        motion_confidence: float = 1.0,
        autonomous_dx: float | None = None,
        autonomous_dy: float | None = None,
        autonomous_variance: float = 64.0,
    ) -> ActionBelief:
        if requested_action is None:
            return ActionBelief(
                requested_action=requested_action,
                previous_action=previous_action,
                executed_fraction_mean=0.0,
                executed_fraction_variance=0.25,
                requested_execution_probability=0.0,
                previous_execution_probability=0.0,
                requested_effect_probability=0.0,
                previous_effect_probability=0.0,
                blocked_probability=1.0,
                autonomous_probability=0.0,
                posterior={"unobserved": 1.0},
                evidence="no_primary_motion",
                confidence=0.0,
            )
        previous_action = previous_action or "NOOP"
        requested_name = motion_action(requested_action)
        # Direct estimator users often supply an already established previous
        # action on their first call.  The stateful carry posterior otherwise
        # propagates the small all-sticky tail across decision boundaries.
        if not self._carry_initialized:
            if previous_action != "NOOP":
                self._carry_posterior = {motion_action(previous_action): 1.0}
            self._carry_initialized = True
        if dx is None or dy is None:
            sticky = self.repeat_action_probability
            rows: list[tuple[str, float, float, str, int]] = []
            for carry_action, carry_probability in self._carry_posterior.items():
                for previous_frames in range(self.frameskip + 1):
                    frame_fraction = (
                        self.frameskip - previous_frames
                    ) / self.frameskip
                    requested_fraction = (
                        1.0
                        if carry_action == requested_name
                        else frame_fraction
                    )
                    prefix_prior = (
                        sticky ** self.frameskip
                        if previous_frames == self.frameskip
                        else (sticky ** previous_frames) * (1.0 - sticky)
                    )
                    probability = carry_probability * prefix_prior
                    rows.append(
                        (
                            f"unobserved:{carry_action}:"
                            f"previous_prefix_{previous_frames}",
                            probability,
                            requested_fraction,
                            carry_action,
                            previous_frames,
                        )
                    )
            posterior = {name: probability for name, probability, *_ in rows}
            fraction_mean = sum(
                probability * fraction
                for _, probability, fraction, _, _ in rows
            )
            fraction_variance = sum(
                probability * (fraction - fraction_mean) ** 2
                for _, probability, fraction, _, _ in rows
            )
            execution_probability = sum(
                probability
                for _, probability, fraction, _, _ in rows
                if fraction >= 0.5
            )
            next_carry: dict[str, float] = {}
            for _, probability, _, carry_action, previous_frames in rows:
                end_action = (
                    carry_action
                    if previous_frames == self.frameskip
                    else requested_name
                )
                next_carry[end_action] = (
                    next_carry.get(end_action, 0.0) + probability
                )
            self._carry_posterior = next_carry
            return ActionBelief(
                requested_action=requested_action,
                previous_action=previous_action,
                executed_fraction_mean=fraction_mean,
                executed_fraction_variance=fraction_variance,
                requested_execution_probability=execution_probability,
                previous_execution_probability=1.0 - execution_probability,
                requested_effect_probability=0.0,
                previous_effect_probability=0.0,
                blocked_probability=0.0,
                autonomous_probability=0.0,
                posterior=posterior,
                evidence="no_primary_motion",
                confidence=0.0,
            )
        requested = self.dynamics.estimate(requested_action)
        hypotheses: dict[str, tuple[float, float, float, str, int]] = {}
        sticky = self.repeat_action_probability
        for carry_action, carry_probability in self._carry_posterior.items():
            previous = self.dynamics.estimate(carry_action)
            for previous_frames in range(self.frameskip + 1):
                frame_fraction = (
                    self.frameskip - previous_frames
                ) / self.frameskip
                # Sticky repetitions of an effect-equivalent action still
                # execute the requested *motion*; displacement cannot and need
                # not distinguish FIRE decorations.
                requested_fraction = (
                    1.0 if carry_action == requested_name else frame_fraction
                )
                if previous_frames == self.frameskip:
                    prefix_prior = sticky ** self.frameskip
                else:
                    prefix_prior = (
                        sticky ** previous_frames
                    ) * (1.0 - sticky)
                prior = carry_probability * prefix_prior
                mean_x = (
                    frame_fraction * requested[0]
                    + (1.0 - frame_fraction) * previous[0]
                )
                mean_y = (
                    frame_fraction * requested[1]
                    + (1.0 - frame_fraction) * previous[1]
                )
                variance = (
                    frame_fraction * (requested[2] + requested[3])
                    + (1.0 - frame_fraction) * (previous[2] + previous[3])
                ) / 2.0
                likelihood = self._gaussian2(
                    dx, dy, mean_x, mean_y, variance
                )
                name = f"{carry_action}:previous_prefix_{previous_frames}"
                hypotheses[name] = (
                    prior,
                    likelihood,
                    requested_fraction,
                    carry_action,
                    previous_frames,
                )

        requested_vector = MOTION_VECTORS.get(motion_action(requested_action), (0.0, 0.0))
        requests_motion = requested_vector != (0.0, 0.0)
        blocked_prior = 0.30 if requests_motion else 0.03
        autonomous_prior = 0.06
        controlled_prior = 1.0 - blocked_prior - autonomous_prior
        # Blocking is a near-zero residual, not a broad explanation for motion
        # in the previous direction.  A tight likelihood lets those two cases
        # remain identifiable after factorising execution from effect.
        blocked_likelihood = self._gaussian2(dx, dy, 0.0, 0.0, 2.25)
        autonomous_mean_x = 0.0 if autonomous_dx is None else autonomous_dx
        autonomous_mean_y = 0.0 if autonomous_dy is None else autonomous_dy
        autonomous_likelihood = self._gaussian2(
            dx,
            dy,
            autonomous_mean_x,
            autonomous_mean_y,
            autonomous_variance,
        )
        unnormalised: dict[str, float] = {}
        evidence_weight = max(0.05, motion_confidence)
        for name, (prior, likelihood, _, _, _) in hypotheses.items():
            unnormalised[f"controlled:{name}"] = (
                prior * controlled_prior * likelihood * evidence_weight
            )
            # Blocking and autonomous motion do not imply that the requested
            # frames failed to execute, so retain the prefix prior in both
            # joint hypotheses.
            unnormalised[f"blocked:{name}"] = (
                prior * blocked_prior * blocked_likelihood
            )
            unnormalised[f"autonomous:{name}"] = (
                prior * autonomous_prior * autonomous_likelihood
            )
        total = sum(unnormalised.values())
        if total <= 1e-20:
            posterior = {"autonomous:unmodelled": 1.0}
        else:
            posterior = {name: value / total for name, value in unnormalised.items()}

        fraction_mean = sum(
            posterior.get(f"{source}:{name}", 0.0) * fraction
            for name, (_, _, fraction, _, _) in hypotheses.items()
            for source in ("controlled", "blocked", "autonomous")
        )
        fraction_variance = sum(
            posterior.get(f"{source}:{name}", 0.0)
            * (fraction - fraction_mean) ** 2
            for name, (_, _, fraction, _, _) in hypotheses.items()
            for source in ("controlled", "blocked", "autonomous")
        )
        execution_probability = sum(
            probability
            for name, probability in posterior.items()
            if name.split(":", 1)[0] in {"controlled", "blocked", "autonomous"}
            and hypotheses.get(name.split(":", 1)[1], (0, 0, 0, "", 0))[2] >= 0.5
        )
        previous_execution_probability = max(0.0, 1.0 - execution_probability)
        blocked_probability = sum(
            value for name, value in posterior.items() if name.startswith("blocked:")
        )
        autonomous_probability = sum(
            value
            for name, value in posterior.items()
            if name.startswith("autonomous:")
        )
        requested_probability = sum(
            value
            for name, value in posterior.items()
            if name.startswith("controlled:")
            and hypotheses[name.split(":", 1)[1]][2] >= 0.5
        )
        previous_probability = sum(
            value
            for name, value in posterior.items()
            if name.startswith("controlled:")
            and hypotheses[name.split(":", 1)[1]][2] < 0.5
        )
        entropy = -sum(value * math.log(max(value, 1e-12)) for value in posterior.values())
        max_entropy = math.log(max(2, len(posterior)))
        confidence = motion_confidence * (1.0 - entropy / max_entropy)

        if blocked_probability + autonomous_probability < 0.35 and confidence > 0.15:
            if motion_action(requested_action) == motion_action(previous_action):
                self.dynamics.update(requested_action, dx, dy, weight=confidence)
            elif fraction_mean >= 0.75:
                self.dynamics.update(
                    requested_action,
                    dx / max(0.5, fraction_mean),
                    dy / max(0.5, fraction_mean),
                    weight=confidence * fraction_mean,
                )

        next_carry: dict[str, float] = {}
        for joint_name, probability in posterior.items():
            parts = joint_name.split(":", 2)
            if len(parts) != 3:
                continue
            hypothesis_name = ":".join(parts[1:])
            _, _, _, carry_action, previous_frames = hypotheses[hypothesis_name]
            end_action = (
                carry_action
                if previous_frames == self.frameskip
                else requested_name
            )
            next_carry[end_action] = next_carry.get(end_action, 0.0) + probability
        carry_total = sum(next_carry.values())
        if carry_total > 0.0:
            self._carry_posterior = {
                name: value / carry_total for name, value in next_carry.items()
            }

        return ActionBelief(
            requested_action=requested_action,
            previous_action=previous_action,
            executed_fraction_mean=fraction_mean,
            executed_fraction_variance=fraction_variance,
            requested_execution_probability=execution_probability,
            previous_execution_probability=previous_execution_probability,
            requested_effect_probability=requested_probability,
            previous_effect_probability=previous_probability,
            blocked_probability=blocked_probability,
            autonomous_probability=autonomous_probability,
            posterior=posterior,
            evidence="primary_track_displacement",
            confidence=max(0.0, min(1.0, confidence)),
        )

    @staticmethod
    def _gaussian2(
        x: float,
        y: float,
        mean_x: float,
        mean_y: float,
        variance: float,
    ) -> float:
        variance = max(1e-3, variance)
        exponent = -0.5 * ((x - mean_x) ** 2 + (y - mean_y) ** 2) / variance
        return math.exp(max(-60.0, exponent)) / (2.0 * math.pi * variance)
