"""Counterexample-guided candidate control and quality-diversity archives."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from typing import Any, Mapping

from .store import ExperienceStore


@dataclass(frozen=True)
class Candidate:
    revision: str
    parent_revision: str | None
    counterexample_signature: str
    strategy_family: str
    representation: str
    hypothesis: str
    predicted_effect: str
    falsification: str

    def __post_init__(self) -> None:
        required = {
            "revision": self.revision,
            "counterexample_signature": self.counterexample_signature,
            "strategy_family": self.strategy_family,
            "representation": self.representation,
            "hypothesis": self.hypothesis,
            "predicted_effect": self.predicted_effect,
            "falsification": self.falsification,
        }
        missing = [name for name, value in required.items() if not str(value).strip()]
        if missing:
            raise ValueError(f"candidate is missing: {', '.join(missing)}")


@dataclass(frozen=True)
class Evaluation:
    median_return: float
    iqm_return: float
    catastrophe_rate: float
    capabilities: frozenset[str] = frozenset()
    complexity: float = 0.0
    complete: bool = True
    metrics: Mapping[str, Any] = field(default_factory=dict)

    @property
    def quality(self) -> float:
        return self.iqm_return - 100.0 * self.catastrophe_rate - 0.01 * self.complexity


@dataclass(frozen=True)
class ArchivedPolicy:
    revision: str
    parent_revision: str | None
    representation: str
    strategy_family: str
    evaluation: Evaluation


@dataclass(frozen=True)
class RepairTarget:
    cluster_id: str
    kind: str
    signature: str
    count: int
    episodes: int
    priority: float


class PolicyArchive:
    """Four explicit archives plus policy genealogy and QD niches."""

    def __init__(self) -> None:
        self.policies: dict[str, ArchivedPolicy] = {}
        self.return_incumbent: str | None = None
        self.safety_incumbent: str | None = None
        self.capability_frontier: set[str] = set()
        self.diversity: dict[str, str] = {}

    def add(
        self,
        candidate: Candidate,
        evaluation: Evaluation,
        *,
        behavior_descriptor: str | None = None,
    ) -> dict[str, bool]:
        if not evaluation.complete:
            return {
                "return_incumbent": False,
                "safety_incumbent": False,
                "capability_frontier": False,
                "diversity": False,
            }
        policy = ArchivedPolicy(
            revision=candidate.revision,
            parent_revision=candidate.parent_revision,
            representation=candidate.representation,
            strategy_family=candidate.strategy_family,
            evaluation=evaluation,
        )
        self.policies[candidate.revision] = policy
        changes = {}
        changes["return_incumbent"] = self._replace_return(policy)
        changes["safety_incumbent"] = self._replace_safety(policy)
        changes["capability_frontier"] = self._update_frontier(policy)
        descriptor = behavior_descriptor or self._descriptor(policy)
        incumbent = self.policies.get(self.diversity.get(descriptor, ""))
        if incumbent is None or policy.evaluation.quality > incumbent.evaluation.quality:
            self.diversity[descriptor] = policy.revision
            changes["diversity"] = True
        else:
            changes["diversity"] = False
        return changes

    def _replace_return(self, policy: ArchivedPolicy) -> bool:
        current = self.policies.get(self.return_incumbent or "")
        if current is None or (
            policy.evaluation.iqm_return,
            -policy.evaluation.catastrophe_rate,
        ) > (
            current.evaluation.iqm_return,
            -current.evaluation.catastrophe_rate,
        ):
            self.return_incumbent = policy.revision
            return True
        return False

    def _replace_safety(self, policy: ArchivedPolicy) -> bool:
        current = self.policies.get(self.safety_incumbent or "")
        if current is None or (
            -policy.evaluation.catastrophe_rate,
            policy.evaluation.iqm_return,
        ) > (
            -current.evaluation.catastrophe_rate,
            current.evaluation.iqm_return,
        ):
            self.safety_incumbent = policy.revision
            return True
        return False

    def _update_frontier(self, policy: ArchivedPolicy) -> bool:
        dominated = set()
        for revision in self.capability_frontier:
            other = self.policies[revision]
            if self._dominates(other.evaluation, policy.evaluation):
                return False
            if self._dominates(policy.evaluation, other.evaluation):
                dominated.add(revision)
        self.capability_frontier.difference_update(dominated)
        self.capability_frontier.add(policy.revision)
        return True

    @staticmethod
    def _dominates(left: Evaluation, right: Evaluation) -> bool:
        no_worse = (
            left.capabilities.issuperset(right.capabilities)
            and left.iqm_return >= right.iqm_return
            and left.catastrophe_rate <= right.catastrophe_rate
            and left.complexity <= right.complexity
        )
        strictly_better = (
            left.capabilities != right.capabilities
            or left.iqm_return > right.iqm_return
            or left.catastrophe_rate < right.catastrophe_rate
            or left.complexity < right.complexity
        )
        return no_worse and strictly_better

    @staticmethod
    def _descriptor(policy: ArchivedPolicy) -> str:
        capabilities = ",".join(sorted(policy.evaluation.capabilities)) or "none"
        return f"{policy.representation}|{policy.strategy_family}|{capabilities}"

    def genealogy(self, revision: str) -> list[str]:
        lineage = []
        seen = set()
        current = revision
        while current:
            if current in seen:
                raise ValueError("cycle in policy genealogy")
            seen.add(current)
            lineage.append(current)
            policy = self.policies.get(current)
            current = None if policy is None else policy.parent_revision
        return lineage

    def to_dict(self) -> dict[str, Any]:
        return {
            "return_incumbent": self.return_incumbent,
            "safety_incumbent": self.safety_incumbent,
            "capability_frontier": sorted(self.capability_frontier),
            "diversity": dict(sorted(self.diversity.items())),
            "policies": {
                revision: asdict(policy)
                for revision, policy in sorted(self.policies.items())
            },
        }


class CEGISController:
    """Enforce evidence and escalation without prescribing candidate grammar."""

    def __init__(
        self,
        *,
        store: ExperienceStore | None = None,
        escalation_threshold: int = 3,
    ) -> None:
        self.store = store
        self.escalation_threshold = escalation_threshold
        self.archive = PolicyArchive()
        self._attempts: dict[str, list[tuple[Candidate, bool]]] = {}

    def select_counterexample(
        self,
        *,
        policy_revision: str | None = None,
    ) -> RepairTarget | None:
        """Choose recurrent, severe unresolved evidence without prescribing a fix."""
        if self.store is None:
            raise RuntimeError("counterexample selection requires an ExperienceStore")
        severity = {
            "death": 10.0,
            "terminal_failure": 9.0,
            "game_over": 9.0,
            "missed_opportunity": 8.0,
            "stall": 6.0,
            "perception_identity": 5.0,
            "action_effect_mismatch": 4.0,
        }
        targets = []
        for row in self.store.counterexample_clusters(
            policy_revision=policy_revision
        ):
            attempts = self._attempts.get(str(row["signature"]), [])
            if attempts and attempts[-1][1]:
                continue
            failures = sum(not improved for _, improved in attempts)
            priority = severity.get(str(row["kind"]), 3.0)
            priority *= math.log2(1 + int(row["count"]))
            priority *= 1.0 + 0.25 * max(0, int(row["episodes"]) - 1)
            priority /= 1.0 + 0.5 * failures
            targets.append(
                RepairTarget(
                    cluster_id=str(row["cluster_id"]),
                    kind=str(row["kind"]),
                    signature=str(row["signature"]),
                    count=int(row["count"]),
                    episodes=int(row["episodes"]),
                    priority=priority,
                )
            )
        return max(targets, key=lambda item: (item.priority, item.count), default=None)

    def propose(self, candidate: Candidate) -> None:
        attempts = self._attempts.get(candidate.counterexample_signature, [])
        failed = [attempt for attempt, improved in attempts if not improved]
        persisted = (
            []
            if self.store is None
            else self.store.failed_hypotheses(candidate.counterexample_signature)
        )
        failed_designs = (
            [
                (str(item["strategy_family"]), str(item["representation"]))
                for item in persisted
            ]
            if self.store is not None
            else [(item.strategy_family, item.representation) for item in failed]
        )
        if len(failed_designs) >= self.escalation_threshold:
            recent = failed_designs[-self.escalation_threshold:]
            same_family = all(
                family == candidate.strategy_family for family, _ in recent
            )
            same_representation = all(
                representation == candidate.representation
                for _, representation in recent
            )
            if same_family and same_representation:
                raise ValueError(
                    "three failed local variants require a new strategy family "
                    "or representation"
                )
        if self.store is not None:
            self.store.record_hypothesis(
                candidate_revision=candidate.revision,
                parent_revision=candidate.parent_revision,
                counterexample_signature=candidate.counterexample_signature,
                strategy_family=candidate.strategy_family,
                representation=candidate.representation,
                hypothesis=candidate.hypothesis,
                predicted_effect=candidate.predicted_effect,
                falsification=candidate.falsification,
            )

    def observe(
        self,
        candidate: Candidate,
        evaluation: Evaluation,
        *,
        improved: bool,
        behavior_descriptor: str | None = None,
    ) -> dict[str, bool]:
        self._attempts.setdefault(candidate.counterexample_signature, []).append(
            (candidate, improved)
        )
        status = "retained" if improved else "rejected"
        if self.store is not None:
            self.store.finish_hypothesis(
                candidate.revision,
                status=status,
                result={
                    "improved": improved,
                    "evaluation": asdict(evaluation),
                },
            )
        if not improved:
            return {}
        changes = self.archive.add(
            candidate,
            evaluation,
            behavior_descriptor=behavior_descriptor,
        )
        if self.store is not None:
            for name, changed in changes.items():
                if not changed:
                    continue
                descriptor = behavior_descriptor or "default"
                self.store.archive(
                    archive_name=name,
                    descriptor=descriptor,
                    policy_revision=candidate.revision,
                    quality=evaluation.quality,
                    evaluation=asdict(evaluation),
                )
        return changes
