"""Small substrate for counterexample-guided policy grounding."""

from .evaluation import EvaluationRunner
from .evidence import EvidencePacket, build_evidence_packet
from .objective import ObjectiveSummary, RobustObjective
from .records import EpisodeEvent, EpisodeResult, Outcome, SeedPanels, SeedRole
from .registry import ExperimentRegistry
from .search import FidelityStage, Grounder, SearchResult
from .sketch import BoolHole, ChoiceHole, IntHole, RealHole, Sketch

__all__ = [
    "BoolHole",
    "ChoiceHole",
    "EpisodeEvent",
    "EpisodeResult",
    "EvaluationRunner",
    "EvidencePacket",
    "ExperimentRegistry",
    "FidelityStage",
    "Grounder",
    "IntHole",
    "ObjectiveSummary",
    "Outcome",
    "RealHole",
    "RobustObjective",
    "SearchResult",
    "SeedPanels",
    "SeedRole",
    "Sketch",
    "build_evidence_packet",
]
