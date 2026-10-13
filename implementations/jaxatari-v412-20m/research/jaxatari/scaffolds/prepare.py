"""Export only sanitized learner inputs; prepare a disabled supervisor config.

No imports of JAX or execution of a learner/environment are needed here.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

BASE = Path(__file__).resolve().parent
GAMES = ("donkeykong", "kingkong", "pong", "frostbite", "kangaroo", "montezumarevenge", "mspacman", "seaquest")
PUBLIC_FILES = ("AGENTS.md", "RUN.md", "GAME.md", "TOOLS.md", "MEMORY.md", "MODEL.md",
                "FRONTIERS.md", "STOP.json", "lab.py", "environment.py", "policy_bundle.py",
                "instruments.py", "INSTRUMENTS.md", "repair.py", "REPAIR.md")


def export(game, destination, run_id):
    if game not in GAMES or not re.fullmatch(r"[a-z0-9][a-z0-9-]{2,79}", run_id):
        raise ValueError("invalid game or run ID")
    destination = Path(destination).resolve()
    if destination.exists(): raise ValueError("destination must be absent; never reuse a capsule")
    config = json.loads((BASE / "EXPERIMENT.json").read_text())
    config.update(game=game, observation_version="jaxatari-seaquest-objects-v1" if game == "seaquest" else f"jaxatari-{game}-semantic-objects-v1")
    # Kangaroo native reset ignores the key; this is an evaluator-only exception.
    if game == "kangaroo" and config.get("sticky_probability") == 0:
        config["evaluation_seeds"] = [0]
    destination.mkdir(parents=True)
    capsule = destination / "capsule"; capsule.mkdir()
    for name in PUBLIC_FILES:
        source = BASE / "games" / game / name if name == "GAME.md" else BASE / "template" / name
        text = source.read_text()
        for token, value in {
            "GAME": game,
            "DEVELOPMENT_SEEDS": ", ".join(map(str, config["development_seeds"])),
            "SCHEMA": (BASE / "games" / game / "SCHEMA.md").read_text().strip(),
            "NATIVE_FRAME_BUDGET": config["native_frame_budget"],
            "LEARNING_SECONDS": config["learning_seconds"],
        }.items(): text = text.replace("{{" + token + "}}", str(value))
        (capsule / name).write_text(text)
    assert (capsule / "MEMORY.md").stat().st_size == 0
    assert set(p.name for p in capsule.iterdir()) == set(PUBLIC_FILES)
    config.update(run_id=run_id, capsule_dir=str(capsule), private_dir=str(destination / "private"),
                  reservation_path=None, codex_executable="/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex")
    common = Path(subprocess.check_output(["git", "-C", str(BASE), "rev-parse", "--git-common-dir"], text=True).strip())
    if not common.is_absolute(): common = BASE / common
    config["learner_python"] = str(common.resolve().parent / ".local/jaxatari/venv/bin/python")
    (destination / "config.json").write_text(json.dumps(config, indent=2)+"\n")
    manifest = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(capsule.iterdir())}
    (destination / "capsule-manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")
    return config


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--game", choices=GAMES)
    p.add_argument("--run-id", required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    selected = BASE.parents[2] / "JAXATARI_EXPERIMENT.json"
    game = args.game or (json.loads(selected.read_text())["game"] if selected.exists() else None)
    if game is None: p.error("specify --game on the shared branch")
    print(json.dumps(export(game, args.output, args.run_id), indent=2))
