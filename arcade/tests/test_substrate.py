"""Properties the method rests on. Kept few and fast on purpose."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from arcade import ArtifactEnvironment, ProbeEnvironment, available_games, load_game
from arcade.audit import audit
from arcade.contracts import ObjectObservation, PolicyObservation
from arcade.life import MAX_FREEZE, locate_impact
from arcade.measure import EpisodeResult, noise_floor, paired_compare

GAME = "seaquest"


def test_game_configs_load():
    assert available_games()
    for name in available_games():
        config = load_game(name)
        assert config.frameskip >= 1
        assert set(config.seed_panels) == {"probe", "search", "held_out"}
        assert not set(config.search_seeds) & set(config.held_out_seeds)


def test_capability_split_holds():
    """The artifact surface hides everything privileged; the audit agrees."""
    with ArtifactEnvironment(GAME, seed=0) as env:
        env.reset(seed=0)
        for name in ("clone_state", "restore_state", "ram"):
            assert not hasattr(env, name)
    with ProbeEnvironment(GAME, seed=0) as probe:
        probe.reset(seed=0)
        assert len(probe.ram()) == 128


def test_audit_rejects_privileged_policies(tmp_path):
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
                (t.reward, t.terminated,
                 tuple((o.category, o.x, o.y) for o in t.observation.objects))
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


def _frame(x):
    objects = (ObjectObservation("Foe", 5.0, 5.0, 1, 1, False),)
    if x is not None:
        objects = (ObjectObservation("Player", x, 0.0, 2, 2, False),) + objects
    return PolicyObservation(objects, 0)


def test_impact_walks_back_over_freeze_then_absence():
    """Move, freeze in place, vanish, counter drops. Attribute the last motion."""
    moving = [(i, _frame(float(i))) for i in range(10)]
    history = (
        moving
        + [(10 + i, _frame(9.0)) for i in range(8)]
        + [(18 + i, _frame(None)) for i in range(14)]
    )
    impact = locate_impact(history, len(history) - 1)
    assert impact.index == len(moving) - 1
    assert (impact.absent_frames, impact.frozen_frames) == (14, 8)
    assert impact.trustworthy

    idle = [(i, _frame(0.0)) for i in range(MAX_FREEZE + 20)]
    assert not locate_impact(idle, len(idle) - 1).trustworthy

    # Frostbite's last life: the episode ends before the sprite is removed,
    # so there is no animation to cross and the index is only the decision
    # the counter dropped on -- measured 7 decisions after the real cause.
    bare = [(i, _frame(float(i))) for i in range(12)]
    impact = locate_impact(bare, len(bare) - 1)
    assert not impact.animated and not impact.trustworthy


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
    report = paired_compare(base, noisy)
    assert report["decisive"] is False and "noise floor" in report["verdict"]
    assert paired_compare(base, clear)["decisive"] is True
    assert noise_floor([r.episode_return for r in base])["detectable_effect"] > 0
