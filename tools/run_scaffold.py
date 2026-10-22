#!/usr/bin/env python3
"""Dispatch a supported scaffold from its pinned installation source snapshot.

Use --list to inspect routes. Remaining arguments are passed unchanged to the
chosen entry point; no source checkout, reservation or run is created here.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys


def installation(repository):
    common = Path(subprocess.check_output(
        ["git", "-C", str(repository), "rev-parse", "--path-format=absolute", "--git-common-dir"],
        text=True).strip()).resolve()
    if common.name != ".git":
        raise RuntimeError("A conventional shared Git installation is required")
    return common.parent


def route(repository, family):
    root = installation(repository)
    routing = json.loads((root / ".local/jaxatari/run-storage-routing.json").read_text())
    entries = routing.get("supported_sources", {})
    if not isinstance(entries, dict) or family not in entries:
        raise RuntimeError(f"Unsupported scaffold {family!r}; inspect --list")
    entry = entries[family]
    commit = entry["commit"]
    source = root / ".local/jaxatari/sources" / commit
    if not source.is_dir():
        raise RuntimeError(f"Pinned installation source is unavailable: {commit}")
    actual = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
    if actual != commit:
        raise RuntimeError("Pinned installation checkout has the wrong commit")
    dirty = subprocess.check_output(["git", "-C", str(source), "status", "--porcelain"], text=True)
    if dirty.strip():
        raise RuntimeError("Pinned installation source was modified; restore its recorded bytes before starting")
    relative = Path(entry["entrypoint"])
    if relative.is_absolute() or ".." in relative.parts:
        raise RuntimeError("Invalid configured scaffold entry point")
    entrypoint = source / relative
    if not entrypoint.is_file():
        raise RuntimeError("Configured scaffold entry point is unavailable")
    return root, source, entrypoint


KANGAROO_SUCCESSORS = {
    'a32-kangaroo-source-v1': 'a32-kangaroo-deterministic-v1',
    'study-experiment-free-kangaroo-v1': 'study-experiment-free-kangaroo-deterministic-v1',
    'study-experiment-rollout-kangaroo-v1': 'study-experiment-rollout-kangaroo-deterministic-v1',
}
KANGAROO_ALIASES = {'kangaroo', 'kangaroo-free', 'kangaroo-rollout'}


DONKEYKONG_SUCCESSORS = {
    'a32-donkeykong-source-v1': 'a32-donkeykong-deterministic-v1',
    'study-experiment-free-donkeykong-v1': 'study-experiment-free-donkeykong-deterministic-v1',
    'study-experiment-rollout-donkeykong-v1': 'study-experiment-rollout-donkeykong-deterministic-v1',
}
DONKEYKONG_ALIASES = {'donkeykong', 'donkeykong-free', 'donkeykong-rollout'}


PONG_SUCCESSORS = {f'{family}-pong-source-v1': f'{family}-pong-deterministic-v1'
                   for family in ('v42', 'v412', 'v413', 'v414')}
PONG_ALIASES = {'pong', 'pong-instruments', 'pong-discovery', 'pong-hypotheses'}


def future_start_route(family, arguments):
    """Select successors only for new recipes; retained execute/status is exact."""
    arguments = list(arguments)
    if (family in ('core', 'paper', 'kangaroo') and len(arguments) >= 2
            and arguments[0] in ('inspect', 'reserve', 'start')):
        profile = arguments[1]
        if profile in KANGAROO_SUCCESSORS:
            arguments[1] = KANGAROO_SUCCESSORS[profile]
            return 'kangaroo', arguments
        if profile in KANGAROO_SUCCESSORS.values() or profile in KANGAROO_ALIASES:
            return 'kangaroo', arguments
    if (family == 'standard' and arguments[:1] == ['start']
            and ('--game=kangaroo' in arguments or any(
                arguments[i:i+2] == ['--game', 'kangaroo'] for i in range(len(arguments))))):
        raise ValueError('New deterministic Kangaroo starts use the single-start successor: '
                         'run_scaffold.py kangaroo start kangaroo --model MODEL '
                         '--reasoning-effort EFFORT --run-id ID --learner PATH --python PATH. '
                         'The historical standard route remains available for existing continuations.')
    if (family in ('core', 'paper', 'donkeykong') and len(arguments) >= 2
            and arguments[0] in ('inspect', 'reserve', 'start')):
        profile = arguments[1]
        if profile in DONKEYKONG_SUCCESSORS:
            arguments[1] = DONKEYKONG_SUCCESSORS[profile]
            return 'donkeykong', arguments
        if profile in DONKEYKONG_SUCCESSORS.values() or profile in DONKEYKONG_ALIASES:
            return 'donkeykong', arguments
    if (family == 'standard' and arguments[:1] == ['start']
            and ('--game=donkeykong' in arguments or any(
                arguments[i:i+2] == ['--game', 'donkeykong'] for i in range(len(arguments))))):
        raise ValueError('New deterministic Donkey Kong starts use the single-start successor: '
                         'run_scaffold.py donkeykong start donkeykong --model MODEL '
                         '--reasoning-effort EFFORT --run-id ID --learner PATH --python PATH. '
                         'The historical standard route remains available for existing continuations.')
    if (family in ('core', 'paper', 'pong') and len(arguments) >= 2
            and arguments[0] in ('inspect', 'reserve', 'start')):
        profile = arguments[1]
        if profile in PONG_SUCCESSORS:
            arguments[1] = PONG_SUCCESSORS[profile]
            return 'pong', arguments
        if profile in PONG_SUCCESSORS.values() or profile in PONG_ALIASES:
            return 'pong', arguments
    if (family == 'standard' and arguments[:1] == ['start']
            and ('--game=pong' in arguments or any(
                arguments[i:i+2] == ['--game', 'pong'] for i in range(len(arguments))))):
        raise ValueError('New deterministic Pong starts use run_scaffold.py pong start pong '
                         '(or pong-instruments, pong-discovery, pong-hypotheses), with explicit '
                         'model, reasoning-effort, run-id, learner and python. Existing continuations retain their source.')
    if (family in ('core', 'paper', 'kingkong-fixed0') and len(arguments) >= 2
            and arguments[0] in ('inspect', 'reserve', 'start')
            and arguments[1] in {
                'kingkong-fixed0-free', 'kingkong-fixed0-rollout',
                'study-experiment-free-kingkong-fixed0-v1',
                'study-experiment-rollout-kingkong-fixed0-v1'}):
        return 'kingkong-fixed0', arguments
    if (family in ('core', 'paper', 'seedbreadth-mspacman') and len(arguments) >= 2
            and arguments[0] in ('inspect', 'reserve', 'start')
            and arguments[1] in {f'study-experiment-{arm}-mspacman-{condition}-v2'
                for arm in ('free','rollout') for condition in ('fixed0','broad8')}):
        return 'seedbreadth-mspacman', arguments
    if (family in ('core', 'paper', 'seedbreadth-access') and len(arguments) >= 2
            and arguments[0] in ('inspect', 'reserve', 'start')
            and arguments[1] in {f'study-experiment-{arm}-{game}-{condition}-v2'
                for arm in ('free','rollout') for game in ('seaquest','frostbite','donkeykong')
                for condition in ('fixed0','broad8')}):
        return 'seedbreadth-access', arguments
    return family, arguments


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--list", action="store_true", help="List installed supported routes without starting anything")
    parser.add_argument("family", nargs="?")
    parser.add_argument("arguments", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    try:
        root = installation(args.repository)
        routing = json.loads((root / ".local/jaxatari/run-storage-routing.json").read_text())
        if args.list:
            print(json.dumps({"enabled": routing.get("enabled"),
                              "supported_sources": routing.get("supported_sources", {})}, indent=2))
            return 0
        if not args.family:
            parser.error("Choose a scaffold family or use --list")
        arguments = args.arguments[1:] if args.arguments[:1] == ["--"] else args.arguments
        family, arguments = future_start_route(args.family, arguments)
        root, source, entrypoint = route(root, family)
        library = root / ".local/jaxatari/run-storage-runtime/run_storage.py"
        expected = routing.get("storage_runtime_sha256")
        if not isinstance(expected, str) or hashlib.sha256(library.read_bytes()).hexdigest() != expected:
            raise RuntimeError("Installed storage runtime differs from its routing hash")
        spec = importlib.util.spec_from_file_location("installed_run_storage", library)
        storage = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(storage)
        # Help/status are read-only; mutation entry points also check admission
        # inside their existing reservation lock, atomically with maintenance.
        if not any(value in ("--help", "-h") for value in arguments) and arguments[:1] != ["status"]:
            storage.require_starts_allowed(root)
        python = root / ".local/jaxatari/venv/bin/python"
        executable = str(python) if python.is_file() else sys.executable
        code = subprocess.run([executable, str(entrypoint), *arguments], cwd=source).returncode
        # Outer postprocessing leaves installed execution pins and recipes intact.
        # Never runs for inspect/reserve/help or while the owned execution lives.
        run_id = None
        if arguments[:1] == ['start'] and '--run-id' in arguments:
            run_id = arguments[arguments.index('--run-id') + 1]
        elif arguments[:1] == ['execute'] and len(arguments) == 2:
            run_id = Path(arguments[1]).name
        if run_id and not any(x in arguments for x in ('--help', '-h')):
            archive = subprocess.run([sys.executable, str(root / 'tools/sqlite_runs.py'),
                '--repository', str(root), 'archive', '--apply', '--run-id', run_id],
                cwd=root)
            if archive.returncode:
                print('SQLite postprocessing incomplete; original execution exit: ' + str(code), file=sys.stderr)
                return code or archive.returncode
        return code
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        print(str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
