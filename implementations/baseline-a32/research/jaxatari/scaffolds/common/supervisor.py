"""Run a fresh Codex learner, broker experiments, then freeze and validate.

Launch only after reviewed configuration, reservations and substrate preflight.
This process owns the lifecycle; it does not depend on the conversation staying
open. The learner runs with a filesystem barrier around coordinator/source data.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime
import hashlib
import gzip
import importlib.metadata
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time

from broker import Broker, final_episode, write_json
from folds import all_development_seeds, normalize_folds
from runtime import ACTION_REPEAT, STICKY_PROBABILITY, LOCAL, ROOT
import learner_runtime
import learner_context


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def runtime_identity():
    upstream=LOCAL/"upstream"
    source_paths=subprocess.check_output(["git","-C",str(upstream),"ls-files","-z"]).decode().split("\0")
    files={str(upstream/p):sha(upstream/p) for p in source_paths if p and (upstream/p).is_file()}
    research = ROOT / "research/jaxatari"
    scaffold = research / "scaffolds"
    # Explicit production closure; no old diagnostics, check capsules or reports.
    sources = [research / name for name in ("policy_process.py", "policy_worker.py")]
    sources += [scaffold / "common" / name for name in (
        "broker.py", "evaluations.py", "experiments.py", "folds.py", "runtime.py", "projection.py", "donkeykong_sensor.py", "mspacman_sensor.py", "kingkong_sensor.py", "supervisor.py", "learner_runtime.py", "learner_context.py")]
    sources += [scaffold / "prepare.py", scaffold / "MANUAL_PROVENANCE.json", scaffold / "learner-model-catalog.json"]
    sources += sorted((scaffold / "template").glob("*"))
    sources += sorted((scaffold / "games").glob("*/*"))
    for p in sources:
        if p.is_file(): files[str(p)] = sha(p)
    for p in sorted((LOCAL/"data/sprites").rglob("*")):
        if p.is_file():files[str(p)]=sha(p)
    return {"files":files,"packages":dict(sorted((d.metadata['Name'],d.version) for d in importlib.metadata.distributions())),
            "python":sys.version,"python_sha256":sha(Path(sys.executable).resolve()),
            "upstream_commit":subprocess.check_output(["git","-C",str(upstream),"rev-parse","HEAD"]).decode().strip(),
            "limitation":"Selected source/assets/interpreter hashes plus package metadata; not all dependency files or full OS image."}


def compress_artifact(path):
    """Lossless archival after writers close; keep the original if compression fails."""
    path = Path(path)
    if not path.is_file():
        return
    target = path.with_name(path.name + ".gz")
    temporary = target.with_name(target.name + ".tmp")
    try:
        with path.open("rb") as source, gzip.open(temporary, "wb") as output:
            shutil.copyfileobj(source, output)
        temporary.replace(target)
        path.unlink()
    finally:
        temporary.unlink(missing_ok=True)


def stop_group(proc):
    if proc.poll() is None:
        os.killpg(proc.pid,signal.SIGTERM)
        try:proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid,signal.SIGKILL);proc.wait()


def utc(ts):
    return datetime.datetime.fromtimestamp(ts,datetime.timezone.utc).isoformat()


def continuation_metadata(config, capsule, private):
    """Validate and privately preserve explicitly declared continuation inputs."""
    continuation = config.get("continuation")
    if continuation is None:
        if config.get("run_kind", "independent") != "independent":
            raise ValueError("non-independent run requires continuation metadata")
        return None
    if config.get("run_kind") != "cumulative-continuation":
        raise ValueError("continuation metadata requires cumulative-continuation run kind")
    required = {
        "parent_run_id", "parent_policy_sha256", "inherited_policy_file",
        "baseline_policy_file", "handoff_file", "handoff_sha256",
        "parent_final_evaluation_excluded", "opaque_parent_history_imported",
    }
    if set(continuation) != required:
        raise ValueError("continuation metadata fields mismatch")
    if continuation["parent_final_evaluation_excluded"] is not True:
        raise ValueError("parent final evaluation must be excluded")
    if continuation["opaque_parent_history_imported"] is not False:
        raise ValueError("opaque parent histories cannot enter a new broker")
    if not isinstance(continuation["parent_run_id"], str) or not continuation["parent_run_id"]:
        raise ValueError("invalid parent run ID")
    for key in ("parent_policy_sha256", "handoff_sha256"):
        value = continuation[key]
        if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
            raise ValueError("invalid continuation digest")
    selected = {}
    for key in ("inherited_policy_file", "baseline_policy_file", "handoff_file"):
        name = continuation[key]
        if not isinstance(name, str) or Path(name).name != name:
            raise ValueError("continuation inputs must be capsule-root files")
        path = capsule / name
        if not path.is_file() or path.is_symlink():
            raise ValueError("missing continuation input: " + key)
        selected[key] = path
    if sha(selected["inherited_policy_file"]) != continuation["parent_policy_sha256"]:
        raise ValueError("inherited policy digest mismatch")
    if sha(selected["baseline_policy_file"]) != continuation["parent_policy_sha256"]:
        raise ValueError("baseline policy digest mismatch")
    if sha(selected["handoff_file"]) != continuation["handoff_sha256"]:
        raise ValueError("continuation handoff digest mismatch")
    shutil.copyfile(selected["inherited_policy_file"], private / "inherited-policy.py")
    return {**continuation, "new_learning_seconds": config["learning_seconds"],
            "new_native_frame_budget": config["native_frame_budget"]}


def stop_certificate_required(budget, learner_exit_code):
    """Require reflection only for a voluntary stop with useful time and frames."""
    remaining_frames = budget["native_frame_budget"] - budget["charged_native_frames"]
    return (learner_exit_code == 0 and remaining_frames >= budget["native_frame_budget"] * .10
            and budget["seconds_remaining"] >= 600)


def validate_stop_certificate(path):
    try:
        certificate = json.loads(Path(path).read_text())
    except (OSError, json.JSONDecodeError):
        raise RuntimeError("early voluntary stop requires a valid STOP.json") from None
    required = {"decision", "reason", "unresolved_high_value_uncertainties", "candidate_experiments"}
    if not isinstance(certificate, dict) or not required.issubset(certificate):
        raise RuntimeError("STOP.json is missing required fields")
    if certificate["decision"] != "stop" or not isinstance(certificate["reason"], str) or len(certificate["reason"].strip()) < 80:
        raise RuntimeError("STOP.json must explicitly justify the stop")
    uncertainties = certificate["unresolved_high_value_uncertainties"]
    experiments = certificate["candidate_experiments"]
    if (not isinstance(uncertainties, list) or any(not isinstance(item, str) or not item.strip() for item in uncertainties)
            or not isinstance(experiments, list)):
        raise RuntimeError("STOP.json uncertainties and experiments must be structured lists")
    fields = {"experiment", "estimated_native_frames", "expected_information", "reason_not_run"}
    for experiment in experiments:
        if not isinstance(experiment, dict) or not fields.issubset(experiment):
            raise RuntimeError("each STOP.json experiment needs cost, value and reason-not-run fields")
        if (not isinstance(experiment["experiment"], str) or not experiment["experiment"].strip()
                or type(experiment["estimated_native_frames"]) is not int
                or experiment["estimated_native_frames"] < 0
                or not isinstance(experiment["expected_information"], str)
                or not experiment["expected_information"].strip()
                or not isinstance(experiment["reason_not_run"], str)
                or not experiment["reason_not_run"].strip()):
            raise RuntimeError("invalid STOP.json candidate experiment")
    return certificate


def validate_action_protocol(config):
    required={"scaffold_version":"jaxatari-baseline-A3.2", "action_repeat":ACTION_REPEAT,
              "sticky_probability":STICKY_PROBABILITY, "startup_noop_frames":0}
    for key,value in required.items():
        if config.get(key) != value:
            raise ValueError("A3 runtime/config mismatch: " + key)


def validate_final_seeds(config, development_seeds):
    """The Kangaroo/sticky0 final panel intentionally reuses deterministic seed0."""
    seeds = config["evaluation_seeds"]
    if config.get("game") == "kangaroo" and config.get("sticky_probability") == 0:
        if not isinstance(seeds, list) or seeds != [0] or type(seeds[0]) is not int:
            raise ValueError("Kangaroo without sticky actions requires final seeds [0]")
        return
    if len(seeds) != 20 or len(set(seeds)) != 20 or any(
            type(s) is not int or s < 0 or s in development_seeds for s in seeds):
        raise ValueError("Twenty distinct reserved held-out seeds outside every development fold required")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--config",type=Path,required=True)
    args=parser.parse_args()
    config=json.loads(args.config.read_text())
    if config.get("status") != "reserved-ready":
        raise RuntimeError("Preparation only: export a fresh capsule and reserve a new run before launch")
    if not config.get("model") or not config.get("reasoning_effort"):
        raise ValueError("Pin the learner model and effort before launch")
    validate_action_protocol(config)
    if config.get("shared_registry_path"):
        registry = json.loads(Path(config["shared_registry_path"]).read_text())
        entry = registry["runs"][config["run_id"]]
        if entry["config_sha256"] != sha(args.config) or entry["evaluation_seeds"] != config["evaluation_seeds"]:
            raise ValueError("shared reservation mismatch")
        actual_commit = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
        if actual_commit != config["source_commit"]:
            raise ValueError("supervisor source revision mismatch")
    reservation = Path(config["reservation_path"])
    reserved = json.loads(reservation.read_text())
    for key in ("game", "run_id", "development_folds", "evaluation_seeds", "learning_seconds", "native_frame_budget", "evaluation_max_decisions", "evaluation_episode_timeout_seconds", "scaffold_version", "action_repeat", "sticky_probability", "startup_noop_frames"):
        if reserved[key] != config[key]: raise ValueError("reservation/config mismatch: " + key)
    normalize_folds(config["development_folds"])
    seeds = config["evaluation_seeds"]
    development_seeds = all_development_seeds(config["development_folds"])
    validate_final_seeds(config, development_seeds)
    private=Path(config['private_dir']);capsule=Path(config['capsule_dir'])
    if not capsule.is_dir() or private.exists(): raise ValueError("Fresh capsule and absent private output required")
    actual_inputs={p.name:sha(p) for p in capsule.iterdir() if p.is_file()}
    if actual_inputs != json.loads((capsule.parent / "capsule-manifest.json").read_text()):
        raise ValueError("capsule differs from prepared manifest")
    private.mkdir(parents=True)

    claim=private/"supervisor.claim"
    with claim.open("x") as f:f.write(str(os.getpid()))
    continuation = continuation_metadata(config, capsule, private)
    write_json(private/"run-config.json", config)
    status_path=private/"status.json"
    base=runtime_identity();write_json(private/"runtime-before.json",base)
    if base["upstream_commit"] != config["upstream_commit"]:
        raise RuntimeError("Unexpected upstream revision")
    if config["learning_seconds"] != 7200 or config["native_frame_budget"] != 1000000:
        raise ValueError("Export a newly versioned capsule before changing the declared budget")
    try:
        context = learner_context.prepare(config, private)
        write_json(private/"learner-context.json", context["metadata"])
        if Path(config["learner_python"]).absolute() != LOCAL / "venv/bin/python":
            raise ValueError("Explicitly select the existing shared main-venv Python")
        public_python = learner_runtime.prepare(capsule, config["learner_python"], config["codex_executable"], [
            ROOT / "research/jaxatari/scaffolds/common/runtime.py", private / "runtime-before.json",
            LOCAL / f"upstream/src/jaxatari/games/jax_{config['game']}.py",
            LOCAL / "venv/lib/python3.12/site-packages/jax/__init__.py",
            private / "codex-home/model-catalog.json",
            *([private / "codex-home/auth.json"] if context["metadata"]["auth_file_copied"] else [])])
        write_json(private/"learner-python-preflight.json", public_python)
    except BaseException as exc:
        write_json(status_path, {"run_id":config["run_id"], "state":"preflight_failed", "learner_started":False,
                                "charged_native_frames":0, "error":type(exc).__name__+": "+str(exc)})
        raise
    subprocess.Popen(["/usr/bin/caffeinate", "-i", "-w", str(os.getpid())],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    start=time.time();deadline=start+config['learning_seconds']
    for name in ("RUN.md", "TOOLS.md"):
        run=capsule/name
        run.write_text(run.read_text().replace("{{LEARNING_START_UTC}}",utc(start)).replace("{{LEARNING_DEADLINE_UTC}}",utc(deadline)))
    capsule_inputs={str(p.relative_to(capsule)):sha(p) for p in capsule.rglob('*') if p.is_file() and '.git' not in p.parts}
    write_json(private/"capsule-inputs.json",capsule_inputs)
    broker=Broker(capsule,private,deadline,config['native_frame_budget'], game=config['game'],
                  development_folds=config["development_folds"])
    status={"run_id":config['run_id'],"run_kind":config.get("run_kind", "independent"),
            "state":"starting_learner","started_at":utc(start),
            "learning_deadline":utc(deadline),"pid":os.getpid(),"capsule":str(capsule)}
    write_json(status_path,status)
    # Native Codex profile applies one Seatbelt sandbox to tools. Wrapping the
    # entire CLI in sandbox-exec prevents nested sandbox application on macOS.
    # Deny all reads except the capsule and minimal system/tool runtime paths.
    # Disable automatic document injection; the fresh prompt reads capsule files.
    command, learner_env = learner_context.launch(config, capsule, private, public_python, context)
    prompt=learner_context.PROMPT
    write_json(private/"learner-launch.json",{"command":command,"prompt":prompt,"model":config['model'],"reasoning_effort":config['reasoning_effort'],"started_at":utc(start),"cli_sha256":sha(config['codex_executable']),"learner_python":public_python,"learner_context":context["metadata"]})
    child=None
    log=stderr=None
    try:
        log=(private/"learner-events.jsonl").open("w")
        stderr=(private/"learner-stderr.log").open("w")
        child=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=log,stderr=stderr,
                               cwd=capsule,env=learner_env,start_new_session=True,text=True)
        child.stdin.write(prompt);child.stdin.close()
        status.update(state="learning",learner_pid=child.pid);write_json(status_path,status)
        last_update=0
        while child.poll() is None and time.time()<deadline:
            worked=broker.poll_once()
            if time.time()-last_update>5:
                status.update(budget=broker.status(),updated_at=utc(time.time()));write_json(status_path,status);last_update=time.time()
            if not worked:time.sleep(0.005)
        timed_out=child.poll() is None
        if timed_out:stop_group(child)
        log.close();stderr.close()
        broker.close()
        for name in ("learner-events.jsonl", "public-history.sqlite"):
            compress_artifact(private/name)
        learning_budget = broker.status()
        status.update(learner_exit_code=child.returncode,learning_budget_exhausted=timed_out,
                      learning_finished_at=utc(time.time()),budget=learning_budget)
        # Freeze a copied single file. No live learner survives into evaluation.
        policy=capsule/"policy.py"
        if not policy.is_file() or policy.is_symlink() or policy.stat().st_size>200_000:
            raise RuntimeError("learner did not leave an eligible single-file policy.py")
        fold_status = learning_budget["development_folds"]
        if any(fold_status[name]["folds_consumed"] < 1 for name in ("validation-a", "validation-b")):
            raise RuntimeError("final evaluation requires one consumed validation-a and validation-b fold")
        if runtime_identity()!=base:raise RuntimeError("trusted runtime changed during learning; final evaluation refused")
        if learner_runtime.python_identity(config["learner_python"]) != public_python["identity"]:
            raise RuntimeError("selected learner Python changed during learning")
        frozen=private/"frozen";frozen.mkdir(exist_ok=False)
        shutil.copyfile(policy,frozen/"policy.py")
        for name in ("MEMORY.md", "MODEL.md", "FRONTIERS.md", "STOP.json", "LEARNING_REPORT.md"):
            if (capsule/name).is_file():shutil.copyfile(capsule/name,frozen/name)
        source=(frozen/"policy.py").read_text()
        freeze={"policy_sha256":sha(frozen/"policy.py"),"runtime_manifest":"../runtime-before.json", "runtime_manifest_sha256":sha(private/"runtime-before.json"),"frozen_at":utc(time.time()),
                "learner_python":public_python["identity"],
                "learning_budget":learning_budget,"learner_exit_code":child.returncode,
                "development_fold_protocol":fold_status,
                "stop_certificate_required":False,
                "stop_certificate_valid":None,
                "research_artifacts":{name:sha(frozen/name) for name in ("MODEL.md", "FRONTIERS.md", "STOP.json") if (frozen/name).is_file()},
                "run_kind":config.get("run_kind", "independent"),
                "information_contract":("public objects + own memory at evaluation; learning reset/step/evaluate only; fresh context; "
                    + ("declared inherited policy and sanitized public-development handoff; parent final evaluation excluded"
                       if continuation else "no prior policy"))}
        if continuation:
            freeze["continuation"] = {**continuation,
                "baseline_policy_unchanged_at_freeze": (
                    (capsule / continuation["baseline_policy_file"]).is_file()
                    and sha(capsule / continuation["baseline_policy_file"]) == continuation["parent_policy_sha256"]),
                "private_inherited_policy_sha256": sha(private / "inherited-policy.py")}
        write_json(frozen/"freeze.json",freeze)
        if child.returncode not in (0,-signal.SIGTERM,-signal.SIGKILL):
            status['learner_nonzero_exit_note']='Last saved candidate evaluated as interrupted/failed learner artifact, not silently successful learning.'
        status.update(state="evaluating",freeze_sha256=sha(frozen/"freeze.json"));write_json(status_path,status)
        # Predeclared held-out seeds are coordinator-only and never broker inputs.
        evaluation=private/"evaluation";evaluation.mkdir(exist_ok=False)
        seeds=config['evaluation_seeds']
        write_json(evaluation/"reservation.json",{"seeds":seeds,"status":"consumed-before-first-episode",
                    "freeze_sha256":sha(frozen/"freeze.json"),"at":utc(time.time()),"max_decisions":config['evaluation_max_decisions']})
        results=[]
        # Two subprocesses, not fork of an initialized JAX runtime.
        script=Path(__file__).resolve()
        def launch_episode(seed):
            target=evaluation/f"seed-{seed}.json"
            cmd=[sys.executable,str(script),"--episode",str(frozen/"policy.py"),str(seed),str(target),str(config['evaluation_max_decisions']), config['game']]
            with (evaluation/f"seed-{seed}.log").open('w') as out:
                proc=subprocess.Popen(cmd,stdout=out,stderr=subprocess.STDOUT,start_new_session=True)
                try:proc.wait(timeout=config['evaluation_episode_timeout_seconds'])
                except subprocess.TimeoutExpired:
                    stop_group(proc)
                    record=json.loads(target.read_text()) if target.exists() else {"seed":seed}
                    record.update(status="censored",outcome="operational_timeout")
                    write_json(target,record)
            if not target.exists():write_json(target,{"seed":seed,"status":"failed","error":"episode process failed before result"})
            return json.loads(target.read_text())
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            futures={pool.submit(launch_episode,s):s for s in seeds}
            for future in concurrent.futures.as_completed(futures):
                results.append(future.result());status['evaluation_completed']=len(results);write_json(status_path,status)
        results.sort(key=lambda r:seeds.index(r['seed']))
        unchanged=runtime_identity()==base and sha(frozen/"policy.py")==freeze['policy_sha256']
        values=sorted(r['return'] for r in results if r.get('status')=='completed')
        summary={"status":"completed" if unchanged and len(values)==len(seeds) else "completed_with_limitations",
                 "episodes":results,"runtime_and_policy_unchanged":unchanged,
                 "run_kind":config.get("run_kind", "independent"),
                 "full_natural_episodes":sum(r.get('outcome')=='game_over' for r in results),
                 "guard_censored":sum(r.get('outcome')=='decision_guard' for r in results),
                 "completed_returns_mean":sum(values)/len(values) if values else None,
                 "completed_returns_median":(values[(len(values)-1)//2]+values[len(values)//2])/2 if values else None,
                 "finished_at":utc(time.time()),
                 "limitation":(("Single fresh-context cumulative continuation from a declared inherited public policy; "
                                if continuation else "Single independent-context coding run; ")
                               + "JAX-specific public observation; no ALE equivalence claim. Censored episodes and interrupted learner status remain explicit.")}
        if continuation:
            summary["continuation_parent_run_id"] = continuation["parent_run_id"]
            summary["parent_policy_sha256"] = continuation["parent_policy_sha256"]
        if len(values)==20:summary['completed_returns_iqm']=sum(values[5:15])/10
        natural = [r["return"] for r in results if r.get("status") == "completed" and r.get("outcome") == "game_over"]
        hns_reference = {"mspacman": (307.3, 6951.6), "frostbite": (65.2, 4334.7), "seaquest": (68.4, 42054.7), "kangaroo": (52.0, 3035.0)}.get(config["game"])
        summary.update(natural_returns_mean=sum(natural)/len(natural) if natural else None,
                       natural_mean_scope="conditional subset if any episodes are censored or failed",
                       failed_episodes=sum(r.get("status") == "failed" for r in results),
                       operational_censored=sum(r.get("outcome") == "operational_timeout" for r in results))
        summary["natural_hns_mean_percent"] = 100*(summary["natural_returns_mean"]-hns_reference[0])/(hns_reference[1]-hns_reference[0]) if natural and hns_reference else None
        summary["hns_reference_status"] = "available" if hns_reference else "unavailable; raw return only"
        write_json(private/"result.json",summary)
        status.update(state=summary['status'],finished_at=summary['finished_at']);write_json(status_path,status)
    except BaseException as exc:
        if child:stop_group(child)
        status.update(state="failed",error=type(exc).__name__+": "+str(exc),finished_at=utc(time.time()), budget=broker.status())
        write_json(status_path,status)
        raise
    finally:
        # Also preserve a failed/interrupted run. A hard host/process kill can
        # leave the latest uncommitted history batch; runs are not resumable.
        for stream in (log, stderr):
            if stream is not None: stream.close()
        broker.close()
        for name in ("learner-events.jsonl", "public-history.sqlite"):
            compress_artifact(private/name)


if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--episode':
        _,_,policy,seed,output,limit,game=sys.argv
        final_episode(Path(policy).read_text(),int(seed),Path(output),int(limit), game=game)
    else:main()
