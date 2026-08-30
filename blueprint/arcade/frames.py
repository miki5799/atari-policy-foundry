"""Raw frame dumps.

Disproportionately valuable: in the reference run every major discovery came
from printing a dozen consecutive frames of every object and reading them.
Reach for this before building any aggregate.
"""

from __future__ import annotations

from typing import Any, Iterable, Sequence

from .contracts import PolicyObservation


def format_frame(
    step: int,
    observation: PolicyObservation,
    *,
    action: Any = None,
    reward: float | None = None,
    telemetry: Any = None,
    player: str = "Player",
    hide: Sequence[str] = (),
    width: int = 5,
) -> str:
    p = observation.first(player)
    head = f"{step:6d}"
    if action is not None:
        head += f" {str(action):>14}"
    head += f" P={(p.x, p.y) if p else None}"
    if telemetry is not None:
        head += f" lives={telemetry.lives}"
    if reward:
        head += f" r={reward:+.0f}"
    body = " ".join(
        f"{o.category[:width]}({o.x:.0f},{o.y:.0f})"
        for o in observation.objects
        if o.category != player and o.category not in hide
    )
    return f"{head}  {body}"


def dump(
    frames: Iterable[tuple[int, PolicyObservation]],
    *,
    actions: Sequence[Any] | None = None,
    telemetry: Sequence[Any] | None = None,
    hide: Sequence[str] = (),
    player: str = "Player",
) -> str:
    lines = []
    for index, (step, observation) in enumerate(frames):
        lines.append(
            format_frame(
                step,
                observation,
                action=actions[index] if actions else None,
                telemetry=telemetry[index] if telemetry else None,
                hide=hide,
                player=player,
            )
        )
    return "\n".join(lines)


def window(
    frames: Sequence[tuple[int, PolicyObservation]],
    centre: int,
    *,
    before: int = 12,
    after: int = 2,
    **kwargs: Any,
) -> str:
    low = max(0, centre - before)
    high = min(len(frames), centre + after + 1)
    return dump(frames[low:high], **kwargs)
