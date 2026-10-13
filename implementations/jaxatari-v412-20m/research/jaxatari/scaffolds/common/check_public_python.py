"""Check all five fresh public capsules using CLI Seatbelt; zero native frames.

Run outside an enclosing sandbox with the selected shared Python interpreter.
The output must be absent; successful and failed attempts are retained.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

import learner_runtime
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from prepare import export, GAMES, BASE


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    result = {"scope":"Five fresh exports and direct CLI Seatbelt profile checks; no model, policy learning or JAX execution",
              "native_frames":0,"status":"running","started_at":time.time(),"games":{}}
    hashes = {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (
        Path(__file__), BASE / "common/learner_runtime.py", BASE / "prepare.py", BASE / "template/lab.py", BASE / "template/environment.py",
        BASE / "template/instruments.py", BASE / "template/INSTRUMENTS.md")}
    try:
        for game in GAMES:
            config = export(game, output / game, "public-python-check-" + game)
            private = output / game / "private"
            private.mkdir()
            private_probe = private / "coordinator-only.json"
            private_probe.write_text('{"diagnostic":"must not be readable"}\n')
            local = Path(config["learner_python"]).parents[2]
            proof = learner_runtime.prepare(config["capsule_dir"], config["learner_python"], config["codex_executable"], [
                BASE / "common/runtime.py", private_probe,
                local / f"upstream/src/jaxatari/games/jax_{game}.py",
                local / "venv/lib/python3.12/site-packages/jax/__init__.py"])
            # Also exercise the actual exported client and capsule-local import
            # under that same profile with the chosen Python command.
            command = [config["codex_executable"], "sandbox", "-P", "learning", "-C", config["capsule_dir"],
                       *proof["cli_options"], "--", "/bin/zsh", "-c", "python3 lab.py evaluate --help && python -c 'import lab,environment,instruments,repair; assert callable(repair.run_cases); assert callable(repair.test_decisions); assert callable(lab.summarize); assert callable(environment.Environment); assert len(environment.ACTIONS) == 18; assert callable(instruments.index_events); assert callable(instruments.compare_policies); assert callable(instruments.find_state); assert callable(instruments.test_predictions)'"]
            import os
            process = subprocess.run(command, text=True, capture_output=True, timeout=30,
                                     env=dict(os.environ, **proof["environment"]))
            if process.returncode or "--verbose" not in process.stdout:
                raise RuntimeError("Exported client command failed: " + process.stderr[-1500:])
            proof["exported_client_check"] = {"command":command,"returncode":process.returncode,"stdout":process.stdout}
            result["games"][game] = proof
        result.update(status="passed", source_hashes=hashes,
                      source_hashes_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==digest for p,digest in hashes.items()))
    except BaseException as error:
        result.update(status="failed", error=type(error).__name__ + ": " + str(error))
        raise
    finally:
        result["finished_at"] = time.time()
        (output / "result.json").write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps({k:v for k,v in result.items() if k not in ("games", "source_hashes")}, indent=2))


if __name__ == "__main__":
    main()
