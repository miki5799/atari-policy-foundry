#!/usr/bin/env python3
"""Qualify actual exported King Kong API signatures without broker/game calls.

The original public files are copied read-only to a temporary import directory;
no bytecode or output is written into historical runs. This is source/interface
qualification only, not live broker/runtime or simulator qualification.
"""
import argparse
import hashlib
import importlib.util
import inspect
import json
from pathlib import Path
import sys
import tempfile

from seed_diagnosis import public_api_shape

HERE = Path(__file__).resolve().parent
RUN_ID = "jaxatari-kingkong-a32-sol61-xhigh-20261006-01"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-repository", type=Path, required=True)
    args = parser.parse_args()
    run = args.raw_repository / ".local/jaxatari/runs" / RUN_ID
    manifest = json.loads((run / "capsule-manifest.json").read_text())
    config = json.loads((run / "config.json").read_text())
    if config["game"] != "kingkong":
        raise ValueError("Expected actual King Kong export")
    source_hashes = {}
    with tempfile.TemporaryDirectory(prefix="kingkong-public-api-") as directory:
        temporary = Path(directory)
        for name in ("lab.py", "environment.py"):
            content = (run / "capsule" / name).read_bytes()
            measured = hashlib.sha256(content).hexdigest()
            if measured != manifest[name]:
                raise ValueError("Historical public interface bytes do not match retained input identity: " + name)
            source_hashes[name] = measured
            (temporary / name).write_bytes(content)
        shape = public_api_shape((temporary / "environment.py").read_text())
        for name in ("lab", "environment"):
            specification = importlib.util.spec_from_file_location(name, temporary / (name + ".py"))
            module = importlib.util.module_from_spec(specification)
            sys.modules[name] = module
            specification.loader.exec_module(module)
        public = sys.modules["environment"]
        signatures = {name: str(inspect.signature(getattr(public.Environment, name)))
                      for name in ("reset", "step", "close")}
        expected = {"reset": "(self, seed=0, *, max_decisions=None)",
                    "step": "(self, action, *, annotation=None)", "close": "(self)"}
        if signatures != expected:
            raise ValueError("Actual imported public signatures differ from prepared diagnostic runner")
    result = {"schema": 1, "date": "2026-10-14", "run_id": RUN_ID, "game": config["game"],
              "source_commit": config["source_commit"], "public_file_sha256": source_hashes,
              "public_api_shape": shape, "imported_public_api_signatures": signatures,
              "python": sys.version, "status": "public-source-and-import-qualified",
              "environment_constructor_calls": 0, "broker_calls": 0, "gameplay_frames": 0,
              "limitations": ["Actual historical exported King Kong public interface inspected/imported, not a fake adapter.",
                              "No broker session/reset/step invoked; live source/runtime/isolation receipt still required before diagnosis.",
                              "Future modified interface must qualify its own exact manifest bytes and signatures before import/execution."]}
    (HERE / "PUBLIC_API_QUALIFICATION.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"status": result["status"], "broker_calls": 0, "frames": 0}))


if __name__ == "__main__":
    main()
