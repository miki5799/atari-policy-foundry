#!/usr/bin/env python3
"""Passive fixed six-slot preparation/admission/reduction; never launch or reserve.

Source draft: no operation is enabled by default. Explicit prepare writes six
fresh exports, configs and proposals only. Root owns freshness, EX/CAS, Main,
loading/context qualification, actual authority and serial Supervisor launches.
"""
import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import re
import statistics
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PUBLIC = {"AGENTS.md", "GAME.md", "RUN.md", "TOOLS.md", "environment.py", "lab.py"}
ARMS = ("control", "journal_instruction")
BLOCKS = ("B1", "B2", "B3")


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(value):
    return json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False).encode() + b"\n"


def read(path, expected=None):
    path = Path(path)
    raw = path.read_bytes()
    require(expected is None or digest(raw) == expected, "Selected input hash changed: " + str(path))
    value = json.loads(raw, parse_constant=lambda x: (_ for _ in ()).throw(ValueError("Nonfinite JSON: " + x)))
    return value, {"path": str(path.absolute()), "sha256": digest(raw), "bytes": len(raw)}


def save(path, value):
    raw = encode(value)
    with Path(path).open("xb") as stream:
        stream.write(raw)
    return {"path": str(Path(path).absolute()), "sha256": digest(raw), "bytes": len(raw)}


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args])


def source_gate(study_pin, runtime_root, runtime_pin):
    require(git(ROOT, "rev-parse", "HEAD").decode().strip() == study_pin and
            not git(ROOT, "status", "--porcelain"), "Exact clean study HEAD required")
    for path in HERE.iterdir():
        if path.is_file():
            require(not path.is_symlink() and path.read_bytes() == git(
                ROOT, "show", study_pin + ":" + str(path.relative_to(ROOT))), "Tracked study bytes")
    runtime_root = Path(runtime_root).resolve(strict=True)
    require(git(runtime_root, "rev-parse", "HEAD").decode().strip() == runtime_pin and
            not git(runtime_root, "status", "--porcelain"), "Exact clean selected runtime HEAD required")
    c, contract_ref = read(HERE / "contract.json")
    core, core_ref = read(HERE / "RUNTIME_CORE.json", c["runtime"]["core_manifest_sha256"])
    listing = git(runtime_root, "ls-tree", "-r", runtime_pin, *core["paths"])
    paths = {row.split(b"\t", 1)[1].decode() for row in listing.splitlines()}
    require(paths == set(core["files"]), "Selected runtime core inventory changed")
    for relative, expected in core["files"].items():
        path = runtime_root / relative
        raw = path.read_bytes()
        require(not path.is_symlink() and len(raw) == expected["bytes"] and
                digest(raw) == expected["sha256"] and raw == git(runtime_root, "show", runtime_pin + ":" + relative),
                "Runtime core bytes changed: " + relative)
    instruction = (HERE / "JOURNAL_INSTRUCTION.txt").read_bytes()
    require(digest(instruction) == c["intervention"]["instruction_sha256"], "Journal instruction changed")
    return c, {"study_source_commit": study_pin, "runtime_source_commit": runtime_pin,
        "runtime_core_anchor_commit": core["anchor_commit"], "runtime_core": core_ref,
        "study_contract": contract_ref,
        "scope": "Selected tracked source byte bridge; not a whole loading/OS or live model qualification"}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def selected_prepare(runtime_root):
    # Fresh isolated process only; never reuse a differently imported family.
    require(not any(name in sys.modules for name in (
        "broker", "runtime", "supervisor", "learner_context", "completion", "telemetry_contract")),
        "Run the passive builder in a fresh isolated Python process")
    return load("journal_v3_selected_prepare", runtime_root / "research/jaxatari/scaffolds/prepare.py")


def selected_scoring(runtime_root):
    directory = runtime_root / "research/jaxatari/scaffolds/common"
    sys.path.insert(0, str(directory))
    return load("journal_v3_selected_scoring", directory / "scoring_contract.py")


def validate_spec(spec, c, identity, output):
    require(spec.get("schema") == "journal-v3-root-reservation-spec-v1", "Explicit Root ReservationSPEC required")
    require(spec.get("study_contract_sha256") == identity["study_contract"]["sha256"] and
            spec.get("study_source_commit") == identity["study_source_commit"] and
            spec.get("runtime_source_commit") == identity["runtime_source_commit"], "SPEC source/contract identity")
    forbidden = {"config_sha256", "registry_sha256", "main_ledger_sha256", "authority_sha256", "prepared_sha256"}
    def no_future(value):
        if isinstance(value, dict):
            require(not forbidden.intersection(value), "No future config/Registry/Main/Authority hash in early SPEC")
            for item in value.values(): no_future(item)
        elif isinstance(value, list):
            for item in value: no_future(item)
    no_future(spec)
    require(spec.get("common_composition") == c["common_composition"] and len(c["common_composition"]) == 26,
            "Exact26-field shared composition")
    require(Path(spec["output_root"]).is_absolute() and Path(spec["output_root"]) == output,
            "SPEC fixes the absolute output root")
    require(Path(spec["shared_registry_path"]).is_absolute(), "Explicit shared Registry path")
    context = spec["learner_runtime_identity"]
    for key, expected in (("model", c["model"]["model"]), ("cli_version", c["model"]["cli_version"]),
            ("cli_sha256", c["model"]["cli_sha256"]), ("model_catalog_sha256", c["model"]["catalog_sha256"]),
            ("qualification_sha256", c["model"]["qualification_sha256"])):
        require(context.get(key) == expected, "Root-provided selected model/runtime identity: " + key)
    require(Path(context["cli_path"]).is_absolute(), "Explicit selected CLI invocation")
    planned = {slot["learner_slot"]: slot for slot in c["design"]["planned_learners"]}
    require(len(planned) == 6 and set(spec["run_ids"]) == set(planned), "All six fixed learner slots")
    run_ids = list(spec["run_ids"].values())
    require(len(set(run_ids)) == 6 and all(type(x) is str and re.fullmatch(r"[A-Za-z0-9_.-]+", x) for x in run_ids),
            "Six distinct safe run IDs")
    require(set(spec["panels"]) == set(BLOCKS), "Exactly three block panels")
    used = set()
    for block in BLOCKS:
        seeds = spec["panels"][block]
        require(isinstance(seeds, list) and len(seeds) == 4 and len(set(seeds)) == 4 and
                all(type(seed) is int and 100000000 <= seed < 2**32 for seed in seeds) and
                not used.intersection(seeds), "Four typed private starts per block, disjoint across blocks")
        used.update(seeds)
    order = spec["serial_slot_order"]
    require(isinstance(order, list) and len(order) == 6 and set(order) == set(planned), "Fixed serial order")
    for offset, block in enumerate(BLOCKS):
        require(set(order[2*offset:2*offset+2]) == {block + "." + arm for arm in ARMS},
                "Predeclared within-block arm order; complete blocks serially")
    require(spec.get("freshness_scope") == "Root rechecks canonical Main, newer branches/retained sources and locked Registry before reservation; this SPEC is not freshness proof",
            "Honest allocation/freshness scope")
    return planned


def public_inputs(capsule):
    require({path.name for path in capsule.iterdir()} == PUBLIC and
            all((capsule / name).is_file() and not (capsule / name).is_symlink() for name in PUBLIC),
            "Exactly six public files, no inherited policy/history/findings")
    return {name: digest((capsule / name).read_bytes()) for name in sorted(PUBLIC)}


def prepare_six(args, c, identity, runtime_root):
    spec, spec_ref = read(args.spec, args.spec_sha256)
    output = args.output.absolute()
    planned = validate_spec(spec, c, identity, output)
    require(not output.exists(), "New exclusive output; failures retained, no automatic retry")
    output.mkdir(parents=True)
    save(output / "PREPARATION_INTENT.json", {"schema": "journal-v3-preparation-intent-v1", "source": identity,
        "reservation_spec": spec_ref, "execution_authorized": False, "registry_mutations": 0,
        "warning": "Pure preparation only; Root owns actual allocation/CAS/freeze/authority"})
    result = {"schema": "journal-v3-six-slot-preparation-v1", "status": "failed-retained",
        "source": identity, "reservation_spec": spec_ref, "slots": {}, "execution_authorized": False}
    original = None
    try:
        prepare = selected_prepare(runtime_root)
        pure = load("journal_v3_v2_pure", HERE / "v2_pure.py")
        allocations, registry, commands = {}, {}, []
        controls = []
        for slot in spec["serial_slot_order"]:
            assigned = planned[slot]
            run_id = spec["run_ids"][slot]
            destination = output / "runs" / run_id
            config = prepare.export("kingkong", destination, run_id,
                codex_executable=spec["learner_runtime_identity"]["cli_path"],
                learning_frames=100000, safety_seconds=7200, final_episode_frames=200000, final_episodes=4,
                instrumented=True, held_finish=True,
                telemetry_log_bytes=1073741824, telemetry_event_slots=65536, telemetry_streams=32)
            default_raw = (destination / "config.json").read_bytes()
            config = pure.study_configuration(config, c)
            composition = prepare.contract_metadata(config)
            require(composition == c["common_composition"] and len(composition) == 26,
                    "Actual selected26-field export must match contract")
            require(config["development_folds"] == c["game"]["development_folds"] and
                    config["evaluation_episode_timeout_seconds"] == 7200,
                    "Unchanged development folds and final operational timeout")
            capsule = destination / "capsule"
            if assigned["arm"] == "journal_instruction":
                path = capsule / "RUN.md"
                path.write_bytes(path.read_bytes() + (HERE / "JOURNAL_INSTRUCTION.txt").read_bytes())
            inputs = public_inputs(capsule)
            # This hash is formed only AFTER the treatment RUN append.
            (destination / "capsule-manifest.json").write_bytes(encode(inputs))
            manifest_raw = (destination / "capsule-manifest.json").read_bytes()
            config.update(status="reserved-ready", run_kind="independent", source_commit=identity["runtime_source_commit"],
                learner_runtime_identity=spec["learner_runtime_identity"],
                shared_registry_path=spec["shared_registry_path"], evaluation_seeds=spec["panels"][assigned["block"]],
                reservation_path=str(destination / "reservation.json"), capsule_manifest_sha256=digest(manifest_raw),
                study_source_commit=identity["study_source_commit"], study_contract_sha256=identity["study_contract"]["sha256"],
                study_reservation_spec_sha256=spec_ref["sha256"], learner_slot=slot)
            selected_raw = encode(config)
            (destination / "config.json").write_bytes(selected_raw)
            with (destination / "reservation.json").open("xb") as stream: stream.write(selected_raw)
            require(not Path(config["private_dir"]).exists(), "Absent per-run private state")
            refs = {name: {"path": str(destination / name), "sha256": digest((destination / name).read_bytes()),
                    "bytes": (destination / name).stat().st_size} for name in
                    ("config.json", "reservation.json", "capsule-manifest.json")}
            result["slots"][slot] = {"run_id": run_id, "block": assigned["block"], "arm": assigned["arm"],
                "public_inputs": inputs, "files": refs, "exporter_default_config_sha256": digest(default_raw)}
            registry[run_id] = dict(path=str(destination), game="kingkong", evaluation_seeds=config["evaluation_seeds"],
                **composition, source_commit=identity["runtime_source_commit"], status="prepared", config_sha256=digest(selected_raw))
            commands.append({"learner_slot": slot, "run_id": run_id, "command": [config["learner_python"],
                str(runtime_root / "research/jaxatari/scaffolds/common/supervisor.py"), "--config", str(destination / "config.json")],
                "cwd": str(runtime_root), "requires_separate_root_authority": True,
                "next_slot_rule": "Root reconciles terminal outcome/owned closure/costs before next launch; no automatic retry/replacement"})
            controls.append((assigned["arm"], capsule))
        control = next(path for arm, path in controls if arm == "control")
        for arm, capsule in controls:
            for name in PUBLIC:
                expected = (control / name).read_bytes()
                if name == "RUN.md" and arm == "journal_instruction": expected += (HERE / "JOURNAL_INSTRUCTION.txt").read_bytes()
                require((capsule / name).read_bytes() == expected, "Journal-only public difference across all six slots")
        for block in BLOCKS:
            allocations[block] = {"state": "unadmitted-proposal", "seeds": spec["panels"][block],
                "root_reservation_sha256": spec_ref["sha256"],
                "actual_run_ids": {arm: spec["run_ids"][block + "." + arm] for arm in ARMS}}
        result["registry_proposal"] = save(output / "REGISTRY_PROPOSAL.json", {"runs": registry,
            "warning": "Proposal only; no mutation, allocation or freshness attestation"})
        result["allocations_proposal"] = save(output / "ALLOCATION_PROPOSAL.json", allocations)
        result["serial_launch_plan"] = save(output / "SERIAL_LAUNCH_PLAN.json", {"schema": "journal-v3-passive-serial-plan-v1",
            "execution_authorized": False, "commands": commands, "parallel_learners": 1,
            "learning_ceiling_total": 600000, "separate_final_ceiling_total": 4800000})
        result.update(status="prepared-unadmitted-not-launched", actual={"learners": 0, "models": 0,
            "auth": 0, "native_frames": 0, "registry_mutations": 0}, shared_composition_fields=26,
            changed_public_files=["RUN.md"], default_export_model="gpt-5.6-sol", selected_model="gpt-6.1-sol",
            selected_reasoning_effort="xhigh")
    except BaseException as error:
        original = error
        result["error"] = {"type": type(error).__name__, "message": str(error)}
        # Preserve failed bytes but remove the normal start-config paths.
        for path in (output / "runs").glob("*/*.json"):
            if path.name in {"config.json", "reservation.json"}:
                try: path.rename(path.with_name("UNADMITTED_" + path.name))
                except BaseException as cleanup:
                    error.add_note("Additional config deactivation error: " + type(cleanup).__name__)
                    result.setdefault("cleanup_errors", []).append(type(cleanup).__name__)
        raise
    finally:
        try: save(output / "PREPARATION_RESULT.json", result)
        except BaseException as reporting:
            if original is None: raise
            original.add_note("Additional preparation-result reporting error: " + type(reporting).__name__)
    return result


def check_prepared(args, c, identity):
    prepared, prepared_ref = read(args.prepared, args.prepared_sha256)
    require(prepared["status"] == "prepared-unadmitted-not-launched" and prepared["source"] == identity,
            "Exact successful preparation/source required")
    spec, spec_ref = read(prepared["reservation_spec"]["path"], prepared["reservation_spec"]["sha256"])
    validate_spec(spec, c, identity, Path(spec["output_root"]))
    registry, registry_ref = read(args.registry, args.registry_sha256)
    main, main_ref = read(args.main_receipt, args.main_receipt_sha256)
    require(main.get("schema") == "root-journal-v3-reservation-v1" and main.get("status") == "committed" and
            main.get("reservation_spec_sha256") == spec_ref["sha256"] and
            main.get("prepared_sha256") == prepared_ref["sha256"], "Root-owned downstream Main reservation receipt")
    require(set(prepared["slots"]) == set(spec["run_ids"]) and
            set(main["config_sha256_by_run"]) == set(spec["run_ids"].values()), "All six Main/config bindings")
    for slot, row in prepared["slots"].items():
        values = {}
        for name, ref in row["files"].items(): values[name] = read(ref["path"], ref["sha256"])[0]
        config = values["config.json"]
        require(values["reservation.json"] == config and row["files"]["reservation.json"]["sha256"] ==
                row["files"]["config.json"]["sha256"], "Config/reservation exact identical bytes")
        require(public_inputs(Path(config["capsule_dir"])) == row["public_inputs"] == values["capsule-manifest.json"],
                "Fresh six-file capsule identity")
        require(not Path(config["private_dir"]).exists() and config["model"] == c["model"]["model"] and
                config["reasoning_effort"] == c["model"]["reasoning_effort"] and
                all(config.get(key) == value for key, value in c["common_composition"].items()), "Unstarted shared study config")
        actual = registry["runs"][row["run_id"]]
        require(actual["config_sha256"] == row["files"]["config.json"]["sha256"] ==
                main["config_sha256_by_run"][row["run_id"]] and actual["status"] == "prepared" and
                actual["source_commit"] == identity["runtime_source_commit"] and
                actual["evaluation_seeds"] == spec["panels"][row["block"]] and
                all(actual.get(key) == value for key, value in c["common_composition"].items()),
                "Actual Registry/Main per-run identity and26-field shared composition")
    return {"schema": "journal-v3-passive-admission-readback-v1", "prepared": prepared_ref,
        "registry_snapshot": registry_ref, "root_main_receipt": main_ref, "six_bindings_match": True,
        "execution_authorized": False, "scope": "Metadata snapshot only; current freshness/EX-CAS, actual Main commit, source/loading/evaluator/O20/held-CLI qualification and per-launch Root authority remain external"}


def reduce_six(args, c, runtime_root):
    records, records_ref = read(args.records, args.records_sha256)
    allocations, allocations_ref = read(args.allocations, args.allocations_sha256)
    pure = load("journal_v3_v2_pure", HERE / "v2_pure.py")
    result = pure.reduce_planned(c, records, allocations, selected_scoring(runtime_root))
    complete = result["complete_pair_n"] == 3
    differences = [pair["difference"] for pair in result["pairs"] if pair["complete"]]
    spread = statistics.stdev(differences) if complete else None
    result.update(schema="journal-v3-six-learner-analysis-v1", records=records_ref, allocations=allocations_ref,
        primary_pair_difference_min=min(differences) if complete else None,
        primary_pair_difference_max=max(differences) if complete else None,
        primary_pair_difference_sample_sd=spread,
        primary_pair_difference_descriptive_standard_error=spread / math.sqrt(3) if complete else None,
        uncertainty_scope=c["analysis"]["uncertainty"], journal_usage="Root codes retained own artifacts after freeze; no exclusion for noncompliance")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study-source-pin", required=True)
    parser.add_argument("--runtime-root", type=Path, required=True)
    parser.add_argument("--runtime-source-pin", required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("prepare", help="Pure exports/proposals only; no reservation or launch")
    p.add_argument("--spec", type=Path, required=True); p.add_argument("--spec-sha256", required=True)
    p.add_argument("--output", type=Path, required=True)
    p = commands.add_parser("check-prepared", help="Read-only explicit Registry/Main metadata snapshot")
    for name in ("prepared", "registry", "main-receipt"):
        p.add_argument("--" + name, type=Path, required=True); p.add_argument("--" + name + "-sha256", required=True)
    p.add_argument("--output", type=Path, required=True)
    p = commands.add_parser("reduce", help="All six planned slots, actual selected scoring, three-pair spread")
    for name in ("records", "allocations"):
        p.add_argument("--" + name, type=Path, required=True); p.add_argument("--" + name + "-sha256", required=True)
    p.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    runtime_root = args.runtime_root.resolve(strict=True)
    c, identity = source_gate(args.study_source_pin, runtime_root, args.runtime_source_pin)
    if args.command == "prepare": result = prepare_six(args, c, identity, runtime_root)
    elif args.command == "check-prepared":
        result = check_prepared(args, c, identity); save(args.output, result)
    else:
        result = reduce_six(args, c, runtime_root); save(args.output, result)
    print(json.dumps({"schema": result["schema"], "status": result.get("status"), "execution_authorized": False}))


if __name__ == "__main__":
    main()
