"""Checks on the properties the whole method rests on."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from arcade import ArtifactEnvironment, ProbeEnvironment, available_games, load_game
from arcade.audit import audit
from arcade.life import DEATH_ANIMATION_SLACK, DeathWatch, impact_step, world_signature
from arcade.measure import EpisodeResult, noise_floor, paired_compare
from arcade.probes import Probe

GAME = "seaquest"


def test_every_game_config_loads():
    assert available_games()
    for name in available_games():
        config = load_game(name)
        assert config.frameskip >= 1
        assert set(config.seed_panels) == {"probe", "search", "held_out"}
        assert not set(config.search_seeds) & set(config.held_out_seeds)


def test_artifact_surface_hides_clone():
    with ArtifactEnvironment(GAME, seed=0) as env:
        env.reset()
        assert not hasattr(env, "clone_state")
        assert not hasattr(env, "restore_state")


def test_restore_is_continuation_exact_under_sticky():
    """A branch must not perturb the trajectory it was cloned from."""
    with ProbeEnvironment(GAME, seed=3) as env:
        env.reset(seed=3)
        for _ in range(30):
            env.step("DOWN")
        snapshot = env.clone_state()
        probe = ("RIGHT", "LEFTFIRE", "DOWN", "UP", "FIRE")

        def rollout():
            return [
                (t.reward, t.terminated, tuple((o.category, o.x, o.y) for o in t.observation.objects))
                for t in (env.step(a) for a in probe)
            ]

        expected = rollout()
        env.restore_state(snapshot)
        for action in ("LEFT", "UPFIRE", "DOWNRIGHT"):
            env.step(action)
        env.restore_state(snapshot)
        assert rollout() == expected


def test_telemetry_lives_beats_hud_life_objects():
    """The trap this substrate exists to close."""
    with ArtifactEnvironment(GAME, seed=0) as env:
        observation = env.reset(seed=0)
        assert env.telemetry().lives == 4
        hud = [o for o in observation.objects if o.category == "Lives"]
        assert hud and hud[0].value == 3, "HUD counter disagrees with the emulator"


def test_death_watch_counts_every_life():
    with ArtifactEnvironment(GAME, seed=0) as env:
        env.reset(seed=0)
        watch = DeathWatch()
        watch.reset(env.telemetry())
        for _ in range(4000):
            transition = env.step("DOWNFIRE")
            watch.update(env.telemetry())
            if transition.terminated:
                break
        assert len(watch.deaths) >= 3


def test_impact_step_walks_back_through_the_freeze():
    frames = []
    with ArtifactEnvironment(GAME, seed=0) as env:
        observation = env.reset(seed=0)
        watch = DeathWatch()
        watch.reset(env.telemetry())
        for step in range(1, 4000):
            frames.append((step, observation))
            transition = env.step("DOWNFIRE")
            observation = transition.observation
            if watch.update(env.telemetry()):
                index = impact_step(frames, len(frames) - 1)
                # The attributed decision is at or before the counter drop, and
                # is one on which the world was still running.
                assert 0 < index <= len(frames) - 1
                assert world_signature(frames[index][1]) != world_signature(
                    frames[index - 1][1]
                )
                return
            if transition.terminated:
                break
    pytest.skip("no death observed")


def test_action_effects_recover_the_movement_grid():
    with Probe(GAME, seed=10, sticky=0.0) as probe:
        probe.advance(40)
        effects = {e.action: (e.dx, e.dy) for e in probe.action_effects()}
    assert effects["RIGHT"] == (4.0, 0.0)
    assert effects["LEFT"] == (-4.0, 0.0)
    assert effects["DOWN"] == (0.0, 4.0)
    assert effects["DOWNRIGHT"] == (4.0, 4.0)
    assert effects["NOOP"] == (0.0, 0.0)


def test_probe_marks_and_branches_are_isolated():
    with Probe(GAME, seed=5, sticky=0.0) as probe:
        probe.advance(40)
        start = probe.mark("start")
        before = probe.player()
        outcomes = probe.branch(start, {"dive": ["DOWN"] * 8, "hold": ["NOOP"] * 8})
        assert outcomes["dive"]["player"].y > outcomes["hold"]["player"].y
        after = probe.player()
        assert (after.x, after.y) == (before.x, before.y), "branch must restore the root"


def test_paired_compare_flags_the_noise_floor():
    """The shape of a real ALE panel: huge spread, tiny inconsistent effect."""
    spread = [0, 9000, 2000, 41000, 700, 15000, 3000, 26000, 1200, 33000, 800, 18000]
    wobble = [+900, -800, +1200, -1500, +200, -300, +1100, -1400, +100, -200, +700, -900]
    base = [EpisodeResult(s, float(spread[s]), 10, "terminated", 1) for s in range(12)]
    noisy = [
        EpisodeResult(s, float(spread[s] + wobble[s]), 10, "terminated", 1)
        for s in range(12)
    ]
    clear = [
        EpisodeResult(s, float(spread[s] * 2 + 20000), 10, "terminated", 1)
        for s in range(12)
    ]
    noisy_report = paired_compare(base, noisy)
    assert noisy_report["decisive"] is False
    assert "noise floor" in noisy_report["verdict"]
    assert paired_compare(base, clear)["decisive"] is True
    assert noise_floor([r.episode_return for r in base])["detectable_effect"] > 0


def test_audit_rejects_privileged_capabilities(tmp_path):
    good = tmp_path / "good.py"
    good.write_text("def make_policy():\n    return None\n")
    assert audit(good) == []
    for source in (
        "from arcade.object_env import ProbeEnvironment\n",
        "def f(e):\n    return e.clone_state()\n",
        "def f(e):\n    return e.telemetry().lives\n",
    ):
        bad = tmp_path / "bad.py"
        bad.write_text(source)
        assert audit(bad), f"audit missed: {source!r}"


def test_ram_is_privileged_to_the_probe_surface():
    with ProbeEnvironment(GAME, seed=0) as probe:
        probe.reset(seed=0)
        assert len(probe.ram()) == 128
    with ArtifactEnvironment(GAME, seed=0) as env:
        env.reset(seed=0)
        assert not hasattr(env, "ram")


def test_death_animation_slack_is_documented_and_generous():
    assert DEATH_ANIMATION_SLACK >= 18


def test_impact_walks_back_over_freeze_then_absence():
    """The full Seaquest death shape: move, freeze in place, vanish, counter."""
    from arcade.contracts import ObjectObservation, PolicyObservation
    from arcade.life import locate_impact

    def frame(x=None):
        objects = (ObjectObservation("Foe", 5.0, 5.0, 1, 1, False),)
        if x is not None:
            objects = (ObjectObservation("Player", x, 0.0, 2, 2, False),) + objects
        return PolicyObservation(objects, 0)

    moving = [(i, frame(float(i))) for i in range(10)]
    frozen = [(10 + i, frame(9.0)) for i in range(8)]
    absent = [(18 + i, frame(None)) for i in range(14)]
    history = moving + frozen + absent

    impact = locate_impact(history, len(history) - 1)
    assert impact.index == len(moving) - 1, "impact is the last decision that moved"
    assert impact.absent_frames == 14
    assert impact.frozen_frames == 8
    assert impact.trustworthy


def test_impact_flags_itself_when_the_walk_back_may_be_idling():
    """A long stationary run is indistinguishable from a freeze; say so."""
    from arcade.contracts import ObjectObservation, PolicyObservation
    from arcade.life import MAX_FREEZE, locate_impact

    def frame(x):
        return PolicyObservation(
            (ObjectObservation("Player", x, 0.0, 2, 2, False),), 0
        )

    history = [(i, frame(0.0)) for i in range(MAX_FREEZE + 20)]
    impact = locate_impact(history, len(history) - 1)
    assert impact.capped and not impact.trustworthy
