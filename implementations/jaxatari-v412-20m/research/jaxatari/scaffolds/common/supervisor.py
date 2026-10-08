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
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time

from broker import Broker, final_episode, write_json
from seeds import validate_seeds
from runtime import LOCAL, ROOT
import learner_runtime
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "template"))
from policy_bundle import freeze_policy, verify_frozen_policy


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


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


def validate_control_contract(config):
    expected = {"scaffold_version": "4.1.2-20M", "action_repeat": 4,
                "sticky_probability": 0, "random_noop_start": None,
                "native_seed_mapping": "v4-split-first",
                "require_research_artifacts": False,
                "diagnostic_access": "public-observations-and-opaque-clones"}
    if any(key not in config or config[key] != value for key, value in expected.items()):
        raise ValueError("JAXAtari v4.1.2-20M requires its declared public access and controls")


def validate_final_seeds(config, development_seeds):
    """The Kangaroo/sticky0 final panel intentionally reuses deterministic seed0."""
    seeds = config["evaluation_seeds"]
    if config.get("game") == "kangaroo" and config.get("sticky_probability") == 0:
        if not isinstance(seeds, list) or seeds != [0] or type(seeds[0]) is not int:
            raise ValueError("Kangaroo without sticky actions requires final seeds [0]")
        return
    if len(seeds) != 20 or len(set(seeds)) != 20 or any(
            type(s) is not int or s < 0 or s in development_seeds for s in seeds):
        raise ValueError("Twenty distinct reserved held-out seeds outside the development pool required")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--config",type=Path,required=True)
    args=parser.parse_args()
    config=json.loads(args.config.read_text())
    if config.get("status") != "reserved-ready":
        raise RuntimeError("Preparation only: export a fresh capsule and reserve a new run before launch")
    if not config.get("model") or not config.get("reasoning_effort"):
        raise ValueError("Pin the learner model and effort before launch")
    reservation = Path(config["reservation_path"])
    reserved = json.loads(reservation.read_text())
    for key in ("game", "run_id", "development_seeds", "evaluation_seeds", "learning_seconds", "native_frame_budget", "evaluation_max_decisions", "evaluation_episode_timeout_seconds", "scaffold_version", "action_repeat", "sticky_probability", "random_noop_start", "native_seed_mapping", "diagnostic_access", "require_research_artifacts"):
        if reserved[key] != config[key]: raise ValueError("reservation/config mismatch: " + key)
    validate_control_contract(config)
    seeds = config["evaluation_seeds"]
    development_seeds = validate_seeds(config["development_seeds"])
    validate_final_seeds(config, development_seeds)
    private=Path(config['private_dir']);capsule=Path(config['capsule_dir'])
    if not capsule.is_dir() or private.exists(): raise ValueError("Fresh capsule and absent private output required")
    private.mkdir(parents=True)

    claim=private/"supervisor.claim"
    with claim.open("x") as f:f.write(str(os.getpid()))
    if config.get("run_kind", "independent") != "independent" or config.get("continuation") is not None:
        raise ValueError("this development scaffold starts fresh learners")
    write_json(private/"run-config.json", config)
    status_path=private/"status.json"
    identity = {"commit":subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip(),
                "dirty":bool(subprocess.check_output(["git", "-C", str(ROOT), "status", "--porcelain"], text=True).strip()),
                "upstream_commit":subprocess.check_output(["git", "-C", str(LOCAL/"upstream"), "rev-parse", "HEAD"], text=True).strip(),
                "python":sys.version}
    write_json(private/"run-identity.json", identity)
    if identity["upstream_commit"] != config["upstream_commit"]:
        raise RuntimeError("Unexpected upstream revision")
    try:
        if Path(config["learner_python"]).absolute() != LOCAL / "venv/bin/python":
            raise ValueError("Explicitly select the existing shared main-venv Python")
        public_python = learner_runtime.prepare(capsule, config["learner_python"], config["codex_executable"], [
            ROOT / "research/jaxatari/scaffolds/common/runtime.py", private / "run-identity.json",
            LOCAL / f"upstream/src/jaxatari/games/jax_{config['game']}.py",
            LOCAL / "venv/lib/python3.12/site-packages/jax/__init__.py"])
        write_json(private/"learner-python-preflight.json", public_python)
    except BaseException as exc:
        write_json(status_path, {"run_id":config["run_id"], "state":"preflight_failed", "learner_started":False,
                                "charged_native_frames":0, "error":type(exc).__name__+": "+str(exc)})
        raise
    start=time.time();deadline=start+config['learning_seconds']
    for name in ("RUN.md", "TOOLS.md"):
        run=capsule/name
        run.write_text(run.read_text().replace("{{LEARNING_START_UTC}}",utc(start)).replace("{{LEARNING_DEADLINE_UTC}}",utc(deadline)))
    capsule_inputs={str(p.relative_to(capsule)):sha(p) for p in capsule.rglob('*') if p.is_file() and '.git' not in p.parts}
    write_json(private/"capsule-inputs.json",capsule_inputs)
    broker=Broker(capsule,private,deadline,config['native_frame_budget'], game=config['game'],
                  development_seeds=config["development_seeds"])
    status={"run_id":config['run_id'],"run_kind":config.get("run_kind", "independent"),
            "state":"starting_learner","started_at":utc(start),
            "learning_deadline":utc(deadline),"pid":os.getpid(),"capsule":str(capsule)}
    write_json(status_path,status)
    # Native Codex profile applies one Seatbelt sandbox to tools. Wrapping the
    # entire CLI in sandbox-exec prevents nested sandbox application on macOS.
    # Deny all reads except the capsule and minimal system/tool runtime paths.
    # Disable automatic document injection; the fresh prompt reads capsule files.
    command=[config['codex_executable'],"exec",
             "--ignore-user-config","--ignore-rules","--ephemeral","--skip-git-repo-check",
             "-C",str(capsule),"-c",'approval_policy="never"',
             "-c",'web_search="disabled"',"-c",'project_doc_max_bytes=0',
             *public_python["cli_options"],
             "-c",'model='+json.dumps(config['model']),
             "-c",'model_reasoning_effort='+json.dumps(config['reasoning_effort']),
             "--json","--output-last-message",str(private/"learner-final.txt"),"-"]
    prompt="Read AGENTS.md, RUN.md, GAME.md and TOOLS.md in this capsule and carry out RUN.md."
    write_json(private/"learner-launch.json",{"command":command,"prompt":prompt,"model":config['model'],"reasoning_effort":config['reasoning_effort'],"started_at":utc(start),"cli_sha256":sha(config['codex_executable']),"learner_python":public_python})
    child=None
    log=stderr=None
    try:
        log=(private/"learner-events.jsonl").open("w")
        stderr=(private/"learner-stderr.log").open("w")
        # Do not inherit the coordinator's app-tool pipe or thread identity.
        learner_env={k:v for k,v in os.environ.items() if not k.startswith("CODEX_") or k=="CODEX_HOME"}
        learner_env.update(public_python["environment"])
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
        # No live learner survives into evaluation. Research prose is optional;
        # its presence does not establish model correctness or successful repair.
        frozen=private/"frozen"
        try:
            policy_manifest = freeze_policy(capsule, frozen)
        except ValueError as exc:
            raise RuntimeError("learner did not leave an eligible policy artifact: " + str(exc)) from None
        for name in ("MEMORY.md", "MODEL.md", "FRONTIERS.md", "STOP.json", "LEARNING_REPORT.md"):
            if (capsule/name).is_file():shutil.copyfile(capsule/name,frozen/name)
        source=(frozen/"policy.py").read_text()
        freeze={"policy_sha256":sha(frozen/"policy.py"),"policy_manifest":policy_manifest,"policy_manifest_sha256":sha(frozen/"policy-manifest.json"),"run_identity":"../run-identity.json","frozen_at":utc(time.time()),
                "learner_python":public_python["identity"],
                "learning_budget":learning_budget,"learner_exit_code":child.returncode,
                "stop_reason":"deadline" if timed_out else "learner_exit",
                "stop_note":"STOP.json" if (frozen/"STOP.json").is_file() else None,
                "research_artifacts":{name:sha(frozen/name) for name in ("MODEL.md", "FRONTIERS.md", "STOP.json") if (frozen/name).is_file()},
                "run_kind":config.get("run_kind", "independent"),
                "information_contract":"Fresh learner; public observations and own memory; learning-only opaque restore."}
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
        unchanged=verify_frozen_policy(frozen, policy_manifest)
        values=sorted(r['return'] for r in results if r.get('status')=='completed')
        summary={"status":"completed" if unchanged and len(values)==len(seeds) else "completed_with_limitations",
                 "episodes":results,"frozen_policy_unchanged":unchanged,
                 "run_kind":config.get("run_kind", "independent"),
                 "full_natural_episodes":sum(r.get('outcome')=='game_over' for r in results),
                 "guard_censored":sum(r.get('outcome')=='decision_guard' for r in results),
                 "completed_returns_mean":sum(values)/len(values) if values else None,
                 "completed_returns_median":(values[(len(values)-1)//2]+values[len(values)//2])/2 if values else None,
                 "finished_at":utc(time.time()),
                 "limitation":"Single fresh-context JAX coding run; no ALE equivalence claim. Censored episodes remain explicit; Git/config provenance does not prove an unchanged dependency installation."}
        if len(values)==20:summary['completed_returns_iqm']=sum(values[5:15])/10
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
