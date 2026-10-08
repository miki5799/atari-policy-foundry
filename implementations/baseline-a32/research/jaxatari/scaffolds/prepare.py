"""Export only sanitized learner inputs; prepare a disabled supervisor config.

No imports of JAX or execution of a learner/environment are needed here.
"""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

BASE = Path(__file__).resolve().parent
GAMES = ("donkeykong", "mspacman", "frostbite", "seaquest", "kangaroo", "kingkong")
PUBLIC_FILES = ("AGENTS.md", "RUN.md", "GAME.md", "TOOLS.md", "lab.py", "environment.py")
SCAFFOLD_VERSION = "jaxatari-baseline-A3.2"


def export(game, destination, run_id):
    if game not in GAMES or not re.fullmatch(r"[a-z0-9][a-z0-9-]{2,79}", run_id):
        raise ValueError("invalid game or run ID")
    destination = Path(destination).resolve()
    if destination.exists(): raise ValueError("destination must be absent; never reuse a capsule")
    config = json.loads((BASE / "games" / game / "EXPERIMENT.json").read_text())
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
            "SCHEMA": (BASE / "games" / game / "SCHEMA.md").read_text().strip(),
            "NATIVE_FRAME_BUDGET": config["native_frame_budget"],
            "LEARNING_SECONDS": config["learning_seconds"],
        }.items(): text = text.replace("{{" + token + "}}", str(value))
        (capsule / name).write_text(text)
    assert set(p.name for p in capsule.iterdir()) == set(PUBLIC_FILES)
    config.update(run_id=run_id, capsule_dir=str(capsule), private_dir=str(destination / "private"),
                  reservation_path=None, codex_executable="/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex")
    common = Path(subprocess.check_output(["git", "-C", str(BASE), "rev-parse", "--git-common-dir"], text=True).strip())
    if not common.is_absolute(): common = BASE / common
    config["learner_python"] = str(common.resolve().parent / ".local/jaxatari/venv/bin/python")
    # This is an authentication source only. The supervisor never inherits its
    # skills/plugins/config/history and creates a separate home for each run.
    config["learner_auth_home"] = str(Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex"))).resolve())
    (destination / "config.json").write_text(json.dumps(config, indent=2)+"\n")
    manifest = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(capsule.iterdir())}
    (destination / "capsule-manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")
    return config


def start(game, destination, run_id, *, launch=True):
    """Reserve, export, and detach the existing supervisor. Never retry a run."""
    repository = BASE.parents[2]
    if subprocess.check_output(["git", "-C", str(repository), "status", "--porcelain"], text=True).strip():
        raise ValueError("commit source changes before launching")
    commit = subprocess.check_output(["git", "-C", str(repository), "rev-parse", "HEAD"], text=True).strip()
    common = Path(subprocess.check_output(["git", "-C", str(repository), "rev-parse", "--git-common-dir"], text=True).strip())
    if not common.is_absolute(): common = repository / common
    shared = common.resolve().parent / ".local/jaxatari"
    registry = shared / "run-registry.json"
    destination = Path(destination).resolve()
    if game not in GAMES:
        raise ValueError("unsupported baseline-A3.2 game")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{2,79}", run_id):
        raise ValueError("invalid run ID")
    def write(path, value):
        temp = path.with_name(path.name + ".tmp")
        temp.write_text(json.dumps(value, indent=2)+"\n")
        temp.replace(path)
    with (shared / "run-registry.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        register = json.loads(registry.read_text())  # Missing registry is an error.
        if run_id in register["runs"] or destination.exists():
            raise ValueError("run already registered or destination exists; do not retry")
        if game == "kangaroo":
            seeds = [0]
        else:
            seed = register["next_seed"]
            if type(seed) is not int or not 100000000 <= seed <= 2**32-20:
                raise ValueError("invalid or exhausted final-seed namespace")
            seeds = list(range(seed, seed+20))
            register["next_seed"] += 20
        register["runs"][run_id] = dict(path=str(destination), game=game,
            evaluation_seeds=seeds, scaffold_version=SCAFFOLD_VERSION,
            source_commit=commit, status="reserved")
        write(registry, register)
    try:
        config = export(game, destination, run_id)
        config.update(status="reserved-ready", source_commit=commit,
                      reservation_path=str(destination / "reservation.json"),
                      shared_registry_path=str(registry), evaluation_seeds=seeds,
                      capsule_manifest_sha256=hashlib.sha256((destination / "capsule-manifest.json").read_bytes()).hexdigest())
        write(destination / "config.json", config)
        write(destination / "reservation.json", config)
        with (shared / "run-registry.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            register = json.loads(registry.read_text())
            register["runs"][run_id]["config_sha256"] = hashlib.sha256((destination / "config.json").read_bytes()).hexdigest()
            register["runs"][run_id]["status"] = "prepared"
            write(registry, register)
        # Freeze source in a detached checkout. Existing historical branches stay untouched.
        source = shared / "sources" / commit
        source.parent.mkdir(exist_ok=True)
        if not source.exists():
            subprocess.run(["git", "-C", str(repository), "worktree", "add", "--detach", str(source), commit],
                           check=True, stdout=subprocess.DEVNULL)
        if subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip() != commit:
            raise ValueError("source snapshot has wrong commit")
        if subprocess.check_output(["git", "-C", str(source), "status", "--porcelain"], text=True).strip():
            raise ValueError("source snapshot was modified")
        command = [config["learner_python"], str(source / "research/jaxatari/scaffolds/common/supervisor.py"),
                   "--config", str(destination / "config.json")]
        if not launch:
            prepared = dict(run_id=run_id, game=game, source_commit=commit, source=str(source),
                            command=command, model=config["model"], reasoning_effort=config["reasoning_effort"],
                            evaluation_seeds=seeds, status="prepared-not-launched")
            write(destination / "prepared.json", prepared)
            return prepared
        with (destination / "supervisor.log").open("w") as log:
            child = subprocess.Popen(command, cwd=source, stdin=subprocess.DEVNULL,
                                     stdout=log, stderr=log, start_new_session=True)
        launch = dict(run_id=run_id, game=game, source_commit=commit, source=str(source),
                      pid=child.pid, command=command, model=config["model"],
                      reasoning_effort=config["reasoning_effort"], evaluation_seeds=seeds)
        write(destination / "launch.json", launch)
        return launch
    except BaseException as exc:
        destination.mkdir(parents=True, exist_ok=True)
        write(destination / "preparation-failure.json", dict(error=type(exc).__name__+": "+str(exc)))
        raise


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--game", choices=GAMES, required=True)
    p.add_argument("--run-id", required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--start", action="store_true", help="Reserve a fresh panel and detach the existing supervisor")
    p.add_argument("--reserve", action="store_true", help="Reserve and freeze a runnable capsule without launching")
    args = p.parse_args()
    if args.start and args.reserve: p.error("choose --start or --reserve")
    result = start(args.game, args.output, args.run_id, launch=not args.reserve) if args.start or args.reserve else export(args.game, args.output, args.run_id)
    print(json.dumps(result, indent=2))
