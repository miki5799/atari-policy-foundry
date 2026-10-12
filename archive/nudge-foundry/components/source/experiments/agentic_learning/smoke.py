"""Short live compatibility smoke; this is not a policy benchmark."""

from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

from .runner import InstrumentedRunner
from .store import ExperienceStore


class ActionDiversePolicy:
    """Exercise action/effect tracking without encoding Seaquest strategy."""

    ACTIONS = ("NOOP", "RIGHT", "LEFT", "UP", "DOWN", "FIRE")

    def reset(self) -> None:
        self.index = 0

    def act(self, belief):
        # Four identical decisions make effects observable while still changing
        # intent often enough to exercise the sticky posterior.
        action = self.ACTIONS[(self.index // 4) % len(self.ACTIONS)]
        self.index += 1
        return action


def run_seaquest(steps: int) -> dict:
    from experiments.seaquest_counterexample_distillation.events import ManualGoalEvents
    from experiments.seaquest_counterexample_distillation.object_env import ArtifactEnvironment

    with tempfile.TemporaryDirectory(prefix="agentic-learning-smoke-") as directory:
        path = Path(directory) / "experience.sqlite3"
        with ExperienceStore(path) as store:
            store.register_policy(
                "action-diverse-smoke",
                representation="test_policy",
                strategy_family="action_panel",
            )
            runner = InstrumentedRunner(
                environment_name="seaquest",
                store=store,
                event_extractor_factory=ManualGoalEvents,
            )
            with ArtifactEnvironment(seed=7) as environment:
                result = runner.run_episode(
                    environment=environment,
                    policy=ActionDiversePolicy(),
                    policy_revision="action-diverse-smoke",
                    seed_role="diagnostic",
                    seed=7,
                    max_steps=steps,
                    regime={
                        "clone_mode": "none",
                        "frameskip": environment.frameskip,
                        "repeat_action_probability": environment.repeat_action_probability,
                        "purpose": "compatibility_smoke",
                    },
                )
            episode = store.fetch_episode(result.episode_id)
            non_hud_tracks = [
                track for track in result.final_belief.tracks if not track.hud
            ]
            return {
                "episode_return": result.episode_return,
                "steps": result.steps,
                "outcome": result.outcome,
                "stored_steps": len(episode["steps"]),
                "stored_events": len(episode["events"]),
                "counterexample_clusters": store.counterexample_clusters(),
                "final_scene": result.final_belief.scene_id,
                "final_non_hud_tracks": len(non_hud_tracks),
                "action_belief": {
                    "confidence": result.final_belief.action.confidence,
                    "requested_effect_probability": (
                        result.final_belief.action.requested_effect_probability
                    ),
                    "blocked_probability": result.final_belief.action.blocked_probability,
                },
                "uncertainty": result.final_belief.uncertainty,
                "world_model": {
                    "motion_regimes": len(result.world_model["motion"]),
                    "risk_bins": len(result.world_model["collision_risk"]),
                    "scene_transitions": len(result.world_model["scene_transitions"]),
                },
            }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--steps", type=int, default=160)
    args = parser.parse_args()
    print(json.dumps(run_seaquest(args.steps), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
