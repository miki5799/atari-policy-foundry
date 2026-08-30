"""A blueprint substrate for discovering symbolic policies in ALE.

The working assumption behind this layout, drawn from a completed Seaquest
run: progress is bottlenecked on *acquiring the game's rules*, not on policy
search or policy representation.  So the substrate invests in instruments that
falsify a world model -- probes, verified death attribution, raw frame dumps,
paired measurement -- and deliberately supplies no policy scaffolding.
"""

from .contracts import (
    ArtifactPolicy,
    ExplainingPolicy,
    ObjectObservation,
    PolicyObservation,
    RegimeLabel,
    StepTransition,
    Telemetry,
)
from .games import GameConfig, available_games, load_game
from .object_env import ArtifactEnvironment, ProbeEnvironment

__all__ = [
    "ArtifactEnvironment",
    "ArtifactPolicy",
    "ExplainingPolicy",
    "GameConfig",
    "ObjectObservation",
    "PolicyObservation",
    "ProbeEnvironment",
    "RegimeLabel",
    "StepTransition",
    "Telemetry",
    "available_games",
    "load_game",
]
