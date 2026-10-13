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
        self._stats: dict[tuple[str | None, str], EffectStats] = {}

    def reset(self) -> None:
        self._stats.clear()

    def estimate(
        self, action: str | None, *, context: str | None = None
    ) -> tuple[float, float, float, float]:
        name = motion_action(action)
        vector = MOTION_VECTORS.get(name, (0.0, 0.0))
        stats = self._stats.get((context, name))
        if stats is None or stats.count < 2.0:
            stats = self._stats.get((None, name))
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

    def update(
        self,
        action: str | None,
        dx: float,
        dy: float,
        *,
        weight: float,
        context: str | None = None,
    ) -> None:
        name = motion_action(action)
        self._stats.setdefault((None, name), EffectStats()).update(dx, dy, weight)
        if context is not None:
            self._stats.setdefault((context, name), EffectStats()).update(dx, dy, weight)

    def snapshot(self) -> dict[str, Mapping[str, float]]:
        return {
            (action if context is None else f"{context}|{action}"): {
                "count": stats.count,
                "mean_x": stats.mean_x,
                "mean_y": stats.mean_y,
                "variance_x": stats.variance_x,
                "variance_y": stats.variance_y,
            }
            for (context, action), stats in sorted(
                self._stats.items(), key=lambda item: (str(item[0][0]), item[0][1])
            )
        }


class StickyActionEstimator:
    """Infer requested/previous action mixture without seeing realized actions.

    Standard sticky dynamics imply a prefix of repeated previous frames before
    the requested action first takes effect.  The posterior therefore ranges
    over every possible prefix length plus a blocked/autonomous hypothesis.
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

    def reset(self) -> None:
        self.dynamics.reset()

    def infer(
        self,
        *,
        dx: float | None,
        dy: float | None,
        requested_action: str | None,
        previous_action: str | None,
        motion_confidence: float = 1.0,
        observed_dx: float | None = None,
        observed_dy: float | None = None,
        transport_dx: float = 0.0,
        transport_dy: float = 0.0,
        motion_regime: str = "unknown",
    ) -> ActionBelief:
        if requested_action is None:
            return ActionBelief(
                requested_action=requested_action,
                previous_action=previous_action,
                executed_fraction_mean=0.0,
                executed_fraction_variance=0.25,
                requested_effect_probability=0.0,
                previous_effect_probability=0.0,
                blocked_probability=1.0,
                requested_execution_probability=0.0,
                previous_execution_probability=0.0,
                observed_dx=observed_dx,
                observed_dy=observed_dy,
                transport_dx=transport_dx,
                transport_dy=transport_dy,
                residual_dx=dx,
                residual_dy=dy,
                motion_regime=motion_regime,
                posterior={"unobserved": 1.0},
                evidence="no_primary_motion",
                confidence=0.0,
            )

        previous_action = previous_action or "NOOP"
        if dx is None or dy is None:
            sticky = self.repeat_action_probability
            prefix_prior = {}
            fractions = {}
            for previous_frames in range(self.frameskip + 1):
                name = f"previous_prefix_{previous_frames}"
                fractions[name] = (self.frameskip - previous_frames) / self.frameskip
                prefix_prior[name] = (
                    sticky ** self.frameskip
                    if previous_frames == self.frameskip
                    else (sticky ** previous_frames) * (1.0 - sticky)
                )
            equivalent_actions = motion_action(requested_action) == motion_action(
                previous_action
            )
            fraction_mean = sum(
                prefix_prior[name] * fraction for name, fraction in fractions.items()
            )
            fraction_variance = sum(
                prefix_prior[name] * (fraction - fraction_mean) ** 2
                for name, fraction in fractions.items()
            )
            requested_execution_probability = sum(
                probability
                for name, probability in prefix_prior.items()
                if fractions[name] >= 0.5
            )
            if equivalent_actions:
                fraction_mean = 1.0
                fraction_variance = 0.0
                requested_execution_probability = 1.0
            return ActionBelief(
                requested_action=requested_action,
                previous_action=previous_action,
                executed_fraction_mean=fraction_mean,
                executed_fraction_variance=fraction_variance,
                requested_effect_probability=0.0,
                previous_effect_probability=0.0,
                blocked_probability=1.0,
                requested_execution_probability=requested_execution_probability,
                previous_execution_probability=1.0
                - requested_execution_probability,
                observed_dx=observed_dx,
                observed_dy=observed_dy,
                transport_dx=transport_dx,
                transport_dy=transport_dy,
                residual_dx=dx,
                residual_dy=dy,
                motion_regime=motion_regime,
                posterior=prefix_prior,
                evidence="no_primary_motion",
                confidence=0.0,
            )

        requested = self.dynamics.estimate(requested_action, context=motion_regime)
        previous = self.dynamics.estimate(previous_action, context=motion_regime)
        hypotheses: dict[str, tuple[float, float, float, float, float]] = {}
        sticky = self.repeat_action_probability
        for previous_frames in range(self.frameskip + 1):
            requested_fraction = (self.frameskip - previous_frames) / self.frameskip
            if previous_frames == self.frameskip:
                prior = sticky ** self.frameskip
            else:
                prior = (sticky ** previous_frames) * (1.0 - sticky)
            mean_x = requested_fraction * requested[0] + (1.0 - requested_fraction) * previous[0]
            mean_y = requested_fraction * requested[1] + (1.0 - requested_fraction) * previous[1]
            variance_x = (
                requested_fraction * requested[2]
                + (1.0 - requested_fraction) * previous[2]
            )
            variance_y = (
                requested_fraction * requested[3]
                + (1.0 - requested_fraction) * previous[3]
            )
            likelihood = self._gaussian2(
                dx, dy, mean_x, mean_y, variance_x, variance_y
            )
            name = f"previous_prefix_{previous_frames}"
            hypotheses[name] = (
                prior,
                likelihood,
                requested_fraction,
                variance_x,
                variance_y,
            )

        requested_vector = MOTION_VECTORS.get(motion_action(requested_action), (0.0, 0.0))
        requests_motion = requested_vector != (0.0, 0.0)
        observed_motion = math.hypot(dx, dy)
        # Directional intent followed by no measurable movement is direct
        # evidence for blocking or an unrealized sticky action.  This hypothesis
        # is deliberately strong enough to survive the model's broad cold-start
        # displacement priors.
        blocked_prior = 0.8 if requests_motion and observed_motion < 0.5 else 0.03
        blocked_likelihood = self._gaussian2(dx, dy, 0.0, 0.0, 9.0, 9.0)
        reliability = max(0.1, min(1.0, motion_confidence))
        blocked_evidence = blocked_prior * blocked_likelihood ** reliability
        effect_evidence = sum(
            prior * likelihood ** reliability
            for prior, likelihood, _, _, _ in hypotheses.values()
        )
        effect_total = effect_evidence + blocked_evidence
        blocked_probability = (
            1.0 if effect_total <= 1e-20 else blocked_evidence / effect_total
        )

        # Sticky execution and physical blocking are factored.  When the
        # observation is well explained by autonomous/blocked motion, the
        # common blocked component makes the prefix posterior revert toward
        # the known sticky-process prior instead of falsely claiming that the
        # previous action executed for every frame.
        ambiguity_weight = blocked_probability * blocked_probability
        unnormalised = {
            name: prior
            * (
                (1.0 - ambiguity_weight) * likelihood ** reliability
                + ambiguity_weight * blocked_likelihood ** reliability
            )
            for name, (prior, likelihood, _, _, _) in hypotheses.items()
        }
        total = sum(unnormalised.values())
        if total <= 1e-20:
            posterior = {
                name: values[0] for name, values in hypotheses.items()
            }
        else:
            posterior = {name: value / total for name, value in unnormalised.items()}

        fraction_mean = sum(
            posterior.get(name, 0.0) * fraction
            for name, (_, _, fraction, _, _) in hypotheses.items()
        )
        fraction_variance = sum(
            posterior.get(name, 0.0) * (fraction - fraction_mean) ** 2
            for name, (_, _, fraction, _, _) in hypotheses.items()
        )
        equivalent_actions = motion_action(requested_action) == motion_action(
            previous_action
        )
        if equivalent_actions:
            fraction_mean = 1.0
            fraction_variance = 0.0
        requested_execution_probability = sum(
            probability
            for name, probability in posterior.items()
            if name in hypotheses and hypotheses[name][2] >= 0.5
        )
        previous_execution_probability = max(
            0.0, 1.0 - requested_execution_probability
        )
        if equivalent_actions:
            requested_execution_probability = 1.0
            previous_execution_probability = 0.0
        requested_probability = (
            1.0 - blocked_probability
        ) * requested_execution_probability
        previous_probability = (
            1.0 - blocked_probability
        ) * previous_execution_probability
        entropy = -sum(value * math.log(max(value, 1e-12)) for value in posterior.values())
        max_entropy = math.log(max(2, len(posterior)))
        confidence = (
            motion_confidence
            * (1.0 - blocked_probability)
            * (1.0 - entropy / max_entropy)
        )

        if blocked_probability < 0.35 and confidence > 0.15:
            if motion_action(requested_action) == motion_action(previous_action):
                self.dynamics.update(
                    requested_action,
                    dx,
                    dy,
                    weight=confidence,
                    context=motion_regime,
                )
            elif fraction_mean >= 0.75:
                self.dynamics.update(
                    requested_action,
                    dx / max(0.5, fraction_mean),
                    dy / max(0.5, fraction_mean),
                    weight=confidence * fraction_mean,
                    context=motion_regime,
                )

        return ActionBelief(
            requested_action=requested_action,
            previous_action=previous_action,
            executed_fraction_mean=fraction_mean,
            executed_fraction_variance=fraction_variance,
            requested_effect_probability=requested_probability,
            previous_effect_probability=previous_probability,
            blocked_probability=blocked_probability,
            requested_execution_probability=requested_execution_probability,
            previous_execution_probability=previous_execution_probability,
            observed_dx=observed_dx,
            observed_dy=observed_dy,
            transport_dx=transport_dx,
            transport_dy=transport_dy,
            residual_dx=dx,
            residual_dy=dy,
            motion_regime=motion_regime,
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
        variance_x: float,
        variance_y: float,
    ) -> float:
        variance_x = max(1e-3, variance_x)
        variance_y = max(1e-3, variance_y)
        exponent = -0.5 * (
            (x - mean_x) ** 2 / variance_x + (y - mean_y) ** 2 / variance_y
        )
        scale = 2.0 * math.pi * math.sqrt(variance_x * variance_y)
        return math.exp(max(-60.0, exponent)) / scale
