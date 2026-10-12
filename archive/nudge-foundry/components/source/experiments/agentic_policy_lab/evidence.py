"""Compact counterexamples and frontiers for the next coding-agent turn."""

from __future__ import annotations

import json
import math
import os
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

import numpy as np

from .records import EpisodeResult, Outcome
from .search import CandidateResult, SearchResult


@dataclass(frozen=True)
class FailureCluster:
    signature: str
    count: int
    fraction: float
    representative_seed: int
    representative_return: float
    seeds: tuple[int, ...]

    def as_dict(self) -> dict[str, Any]:
        return {
            "signature": self.signature,
            "count": self.count,
            "fraction": self.fraction,
            "representative_seed": self.representative_seed,
            "representative_return": self.representative_return,
            "seeds": list(self.seeds),
        }


@dataclass(frozen=True)
class PlateauDecision:
    plateau: bool
    improvement: float
    required_improvement: float
    persistent_failure_fraction: float
    recommendation: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "plateau": self.plateau,
            "improvement": self.improvement,
            "required_improvement": self.required_improvement,
            "persistent_failure_fraction": self.persistent_failure_fraction,
            "recommendation": self.recommendation,
        }


@dataclass(frozen=True)
class FidelityTransfer:
    from_stage: str
    to_stage: str
    paired_candidates: int
    utility_rank_correlation: float | None
    early_winner_late_rank: int | None
    reliable: bool | None

    def as_dict(self) -> dict[str, Any]:
        return {
            "from_stage": self.from_stage,
            "to_stage": self.to_stage,
            "paired_candidates": self.paired_candidates,
            "utility_rank_correlation": self.utility_rank_correlation,
            "early_winner_late_rank": self.early_winner_late_rank,
            "reliable": self.reliable,
        }


@dataclass(frozen=True)
class EvidencePacket:
    search: SearchResult
    failure_clusters: tuple[FailureCluster, ...]
    frontiers: Mapping[str, tuple[str, ...]]
    parameter_signal: Mapping[str, float]
    fidelity_transfer: tuple[FidelityTransfer, ...]
    plateau: PlateauDecision

    def as_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "agentic-policy-evidence-v1",
            "search": self.search.as_dict(),
            "failure_clusters": [cluster.as_dict() for cluster in self.failure_clusters],
            "frontiers": {name: list(values) for name, values in self.frontiers.items()},
            "parameter_signal": dict(self.parameter_signal),
            "fidelity_transfer": [
                transfer.as_dict() for transfer in self.fidelity_transfer
            ],
            "plateau": self.plateau.as_dict(),
        }

    def write(self, directory: str | Path) -> tuple[Path, Path]:
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        json_path = directory / "evidence.json"
        markdown_path = directory / "EVIDENCE.md"
        _atomic_text(json_path, json.dumps(self.as_dict(), indent=2, sort_keys=True) + "\n")
        _atomic_text(markdown_path, self.to_markdown())
        return json_path, markdown_path

    def to_markdown(self) -> str:
        best = self.search.best
        baseline = self.search.baseline
        comparison_stage = baseline.latest.stage.name
        lines = [
            f"# Evidence: {self.search.sketch_name}",
            "",
            "## Decision",
            "",
            self.plateau.recommendation,
            "",
            "## Headline",
            "",
            f"- Best final configuration: `{best.config_hash[:12]}`",
            f"- Best final utility: {best.latest.summary.utility:.3f}",
            f"- Best final mean / lower tail: {best.latest.summary.mean_return:.3f} / "
            f"{best.latest.summary.lower_quantile:.3f}",
            f"- Default {comparison_stage} utility: "
            f"{baseline.latest.summary.utility:.3f}",
            f"- Common-panel improvement over default: {self.plateau.improvement:.3f}",
            "",
            "## Best configuration",
            "",
            "```json",
            json.dumps(best.configuration, indent=2, sort_keys=True),
            "```",
            "",
            "## Recurring counterexamples",
            "",
        ]
        if self.failure_clusters:
            for cluster in self.failure_clusters[:8]:
                lines.append(
                    f"- `{cluster.signature}`: {cluster.count} episodes "
                    f"({cluster.fraction:.0%}); representative seed "
                    f"{cluster.representative_seed}, return "
                    f"{cluster.representative_return:.3f}"
                )
        else:
            lines.append("- No generic failure events were reported.")
        lines.extend(["", "## Parameter signal", ""])
        for name, signal in sorted(
            self.parameter_signal.items(), key=lambda item: item[1], reverse=True
        ):
            lines.append(f"- `{name}`: {signal:.3f}")
        lines.extend(["", "## Frontiers", ""])
        for name, config_hashes in self.frontiers.items():
            short = ", ".join(f"`{value[:12]}`" for value in config_hashes) or "none"
            lines.append(f"- {name}: {short}")
        lines.extend(["", "## Fidelity transfer", ""])
        if not self.fidelity_transfer:
            lines.append("- Only one fidelity was evaluated.")
        for transfer in self.fidelity_transfer:
            correlation = (
                "unknown"
                if transfer.utility_rank_correlation is None
                else f"{transfer.utility_rank_correlation:.3f}"
            )
            lines.append(
                f"- {transfer.from_stage} -> {transfer.to_stage}: "
                f"{transfer.paired_candidates} paired candidates, utility-rank "
                f"correlation {correlation}, early winner late rank "
                f"{transfer.early_winner_late_rank or 'unknown'}, reliable="
                f"{transfer.reliable}."
            )
        lines.extend(
            [
                "",
                "## Structural revision contract",
                "",
                "If the plateau rule fired, do not merely widen the same constants. "
                "Choose the most limiting layer—perception, temporal belief, dynamics, "
                "action/option abstraction, objective, or controller structure. State "
                "the causal hypothesis, predicted behavioral change, cheapest decisive "
                "test, and rollback condition before creating a new sketch revision.",
                "",
            ]
        )
        return "\n".join(lines)


def _atomic_text(path: Path, text: str) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    os.replace(temporary, path)


def _failure_clusters(
    episodes: Sequence[EpisodeResult], catastrophe_floor: float | None
) -> tuple[FailureCluster, ...]:
    grouped: dict[str, list[EpisodeResult]] = defaultdict(list)
    for episode in episodes:
        signatures = set()
        if episode.outcome is not Outcome.TERMINATED:
            signatures.add(f"outcome:{episode.outcome.value}")
        if catastrophe_floor is not None and episode.episode_return < catastrophe_floor:
            signatures.add("catastrophic_return")
        signatures.update(
            f"event:{event.kind}" for event in episode.events if event.failure
        )
        for signature in signatures:
            grouped[signature].append(episode)
    clusters = []
    for signature, members in grouped.items():
        representative = min(members, key=lambda episode: episode.episode_return)
        clusters.append(
            FailureCluster(
                signature=signature,
                count=len(members),
                fraction=len(members) / len(episodes),
                representative_seed=representative.seed,
                representative_return=representative.episode_return,
                seeds=tuple(sorted(episode.seed for episode in members)),
            )
        )
    return tuple(sorted(clusters, key=lambda cluster: (-cluster.count, cluster.signature)))


def _dominates(left: Sequence[float], right: Sequence[float]) -> bool:
    return all(a >= b for a, b in zip(left, right, strict=True)) and any(
        a > b for a, b in zip(left, right, strict=True)
    )


def _frontier(
    candidates: Sequence[CandidateResult],
    vector: Callable[[CandidateResult], Sequence[float]],
) -> tuple[str, ...]:
    result = []
    for candidate in candidates:
        point = vector(candidate)
        if not any(
            other is not candidate and _dominates(vector(other), point)
            for other in candidates
        ):
            result.append(candidate.config_hash)
    return tuple(result)


def _parameter_signal(candidates: Sequence[CandidateResult]) -> dict[str, float]:
    """Cheap univariate signal used for attention, never causal attribution."""

    if len(candidates) < 3:
        return {name: 0.0 for name in candidates[0].configuration}
    utilities = np.asarray(
        [candidate.evaluations[0].summary.utility for candidate in candidates], dtype=float
    )
    signals = {}
    for name in candidates[0].configuration:
        values = [candidate.configuration[name] for candidate in candidates]
        if all(
            isinstance(value, (int, float)) and not isinstance(value, bool)
            for value in values
        ):
            numeric = np.asarray(values, dtype=float)
            if np.std(numeric) < 1e-12 or np.std(utilities) < 1e-12:
                signal = 0.0
            else:
                signal = abs(float(np.corrcoef(numeric, utilities)[0, 1]))
        else:
            groups: dict[str, list[float]] = defaultdict(list)
            for value, utility in zip(values, utilities, strict=True):
                groups[repr(value)].append(float(utility))
            group_means = [sum(group) / len(group) for group in groups.values()]
            signal = (
                float(np.std(group_means) / (np.std(utilities) + 1e-12))
                if len(group_means) > 1
                else 0.0
            )
        signals[name] = min(signal, 1.0) if math.isfinite(signal) else 0.0
    return signals


def _average_ranks(values: Sequence[float]) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    order = np.argsort(values, kind="stable")
    ranks = np.empty(len(values), dtype=float)
    position = 0
    while position < len(values):
        end = position + 1
        while end < len(values) and values[order[end]] == values[order[position]]:
            end += 1
        ranks[order[position:end]] = (position + end - 1) / 2.0
        position = end
    return ranks


def _fidelity_transfer(search: SearchResult) -> tuple[FidelityTransfer, ...]:
    transfers = []
    for stage_index in range(len(search.stages) - 1):
        before_name = search.stages[stage_index].name
        after_name = search.stages[stage_index + 1].name
        paired = [
            candidate
            for candidate in search.candidates
            if len(candidate.evaluations) > stage_index + 1
        ]
        if len(paired) < 3:
            correlation = None
            winner_rank = None
            reliable = None
        else:
            before = [
                candidate.evaluations[stage_index].summary.utility
                for candidate in paired
            ]
            after = [
                candidate.evaluations[stage_index + 1].summary.utility
                for candidate in paired
            ]
            before_ranks = _average_ranks(before)
            after_ranks = _average_ranks(after)
            if np.std(before_ranks) < 1e-12 or np.std(after_ranks) < 1e-12:
                correlation = 0.0
            else:
                correlation = float(np.corrcoef(before_ranks, after_ranks)[0, 1])
            early_winner = int(np.argmax(before))
            late_order = np.argsort(-np.asarray(after), kind="stable")
            winner_rank = int(np.flatnonzero(late_order == early_winner)[0]) + 1
            reliable = correlation >= 0.3 and winner_rank <= math.ceil(len(paired) / 2)
        transfers.append(
            FidelityTransfer(
                from_stage=before_name,
                to_stage=after_name,
                paired_candidates=len(paired),
                utility_rank_correlation=correlation,
                early_winner_late_rank=winner_rank,
                reliable=reliable,
            )
        )
    return tuple(transfers)


def build_evidence_packet(
    search: SearchResult,
    *,
    catastrophe_floor: float | None,
    minimum_relative_improvement: float = 0.03,
    persistent_failure_fraction: float = 0.4,
    minimum_candidates_for_plateau: int = 8,
) -> EvidencePacket:
    """Compress a complete search into evidence actionable by a coding agent."""

    common_panel = tuple(search.candidates)
    baseline = search.baseline
    comparison_index = len(baseline.evaluations) - 1
    comparable = tuple(
        candidate
        for candidate in common_panel
        if len(candidate.evaluations) > comparison_index
        and candidate.evaluations[comparison_index].stage.name
        == baseline.evaluations[comparison_index].stage.name
    )
    baseline_utility = baseline.evaluations[comparison_index].summary.utility
    best_comparable = max(
        comparable,
        key=lambda candidate: candidate.evaluations[comparison_index].summary.utility,
    )
    improvement = (
        best_comparable.evaluations[comparison_index].summary.utility
        - baseline_utility
    )
    required = minimum_relative_improvement * max(abs(baseline_utility), 1.0)
    clusters = _failure_clusters(search.best.latest.panel.episodes, catastrophe_floor)
    fidelity_transfer = _fidelity_transfer(search)
    unreliable_fidelity = any(
        transfer.reliable is False for transfer in fidelity_transfer
    )
    recurring = max((cluster.fraction for cluster in clusters), default=0.0)
    plateau = (
        len(common_panel) >= minimum_candidates_for_plateau
        and improvement < required
        and recurring >= persistent_failure_fraction
    )
    if unreliable_fidelity:
        recommendation = (
            "The cheap fidelity does not rank candidates consistently with the next "
            "stage. Do not spend more search budget on this proxy; raise its fidelity "
            "or replace it with evidence that predicts complete behavior. Retain the "
            "best complete-search candidate only as an exploratory frontier."
        )
    elif plateau:
        recommendation = (
            "Grounding has plateaued while a failure cluster persists. Create a new "
            "sketch revision aimed at the limiting representation or mechanism."
        )
    else:
        recommendation = (
            "Retain the best grounded policy. Continue grounding or validate only "
            "if the performance signal justifies fresh held-out seeds."
        )
    frontiers = {
        "robust": _frontier(
            common_panel,
            lambda candidate: (
                candidate.evaluations[0].summary.utility,
                candidate.evaluations[0].summary.lower_quantile,
                candidate.evaluations[0].summary.mean_return,
            ),
        ),
        "safety": _frontier(
            common_panel,
            lambda candidate: (
                candidate.evaluations[0].summary.lower_quantile,
                -candidate.evaluations[0].summary.catastrophe_rate,
                candidate.evaluations[0].summary.termination_rate,
            ),
        ),
        "coverage": _frontier(
            common_panel,
            lambda candidate: (
                candidate.evaluations[0].summary.coverage,
                candidate.evaluations[0].summary.utility,
            ),
        ),
        "opportunity": _frontier(
            common_panel,
            lambda candidate: (
                candidate.evaluations[0].summary.maximum_return,
                candidate.evaluations[0].summary.coverage,
            ),
        ),
    }
    return EvidencePacket(
        search=search,
        failure_clusters=clusters,
        frontiers=frontiers,
        parameter_signal=_parameter_signal(common_panel),
        fidelity_transfer=fidelity_transfer,
        plateau=PlateauDecision(
            plateau=plateau,
            improvement=improvement,
            required_improvement=required,
            persistent_failure_fraction=recurring,
            recommendation=recommendation,
        ),
    )
