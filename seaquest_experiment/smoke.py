"""Short real-environment check; never a performance result."""

from __future__ import annotations

import json

from .object_env import ArtifactEnvironment, SearchEnvironment
from .temporal import TemporalStateBuilder


def main() -> None:
    with ArtifactEnvironment(seed=0) as environment:
        observation = environment.reset()
        tracker = TemporalStateBuilder()
        first_belief = tracker.update(
            observation, None, action_meanings=environment.action_meanings
        )
        transition = environment.step("RIGHTFIRE")
        second_belief = tracker.update(
            transition.observation,
            "RIGHTFIRE",
            action_meanings=environment.action_meanings,
        )
        artifact_summary = {
            "objects_at_reset": len(observation.objects),
            "categories": sorted({obj.category for obj in observation.objects}),
            "tracks_at_reset": len(first_belief["tracks"]),
            "tracks_after_step": len(second_belief["tracks"]),
            "action_effect_belief": second_belief["action_effect_belief"],
            "artifact_has_clone": hasattr(environment, "clone_state"),
        }

    with SearchEnvironment(seed=0) as environment:
        environment.reset()
        snapshot = environment.clone_state()
        first = environment.step("DOWNFIRE")
        environment.restore_state(snapshot)
        second = environment.step("DOWNFIRE")
        clone_exact = first == second

    print(json.dumps({
        "artifact": artifact_summary,
        "search_clone_continuation_exact": clone_exact,
        "performance_result": False,
    }, indent=2))
    if artifact_summary["artifact_has_clone"] or not clone_exact:
        raise SystemExit("interface smoke failed")


if __name__ == "__main__":
    main()
