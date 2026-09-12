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
from runtime import LOCAL, ROOT
import learner_runtime


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def runtime_identity():
    upstream=LOCAL/"upstream"
    source_paths=subprocess.check_output(["git","-C",str(upstream),"ls-files","-z"]).decode().split("\0")
    files={str(upstream/p):sha(upstream/p) for p in source_paths if p and (upstream/p).is_file()}
    for p in sorted((ROOT/"research/jaxatari").glob("*.py")):
        files[str(p)]=sha(p)
    for p in sorted((ROOT/"research/jaxatari/scaffolds").rglob("*")):
        if p.is_file() and p.suffix in {".py", ".md", ".json"} and "checks" not in p.parts:
            files[str(p)]=sha(p)
    for p in sorted((LOCAL/"data/sprites").rglob("*")):
        if p.is_file():files[str(p)]=sha(p)
    return {"files":files,"packages":dict(sorted((d.metadata['Name'],d.version) for d in importlib.metadata.distributions())),
            "python":sys.version,"python_sha256":sha(Path(sys.executable).resolve()),
            "upstream_commit":subprocess.check_output(["git","-C",str(upstream),"rev-parse","HEAD"]).decode().strip(),
            "limitation":"Selected source/assets/interpreter hashes plus package metadata; not all dependency files or full OS image."}


def stop_group(proc):
    if proc.poll() is None:
        os.killpg(proc.pid,signal.SIGTERM)
        try:proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid,signal.SIGKILL);proc.wait()


def utc(ts):
    return datetime.datetime.fromtimestamp(ts,datetime.timezone.utc).isoformat()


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
    for key in ("game", "run_id", "evaluation_seeds", "learning_seconds", "native_frame_budget", "evaluation_max_decisions", "evaluation_episode_timeout_seconds"):
        if reserved[key] != config[key]: raise ValueError("reservation/config mismatch: " + key)
    seeds = config["evaluation_seeds"]
    if len(seeds) != 20 or len(set(seeds)) != 20 or any(type(s) is not int or s in range(8) for s in seeds):
        raise ValueError("Twenty distinct reserved held-out seeds outside development panel required")
    private=Path(config['private_dir']);capsule=Path(config['capsule_dir'])
    if not capsule.is_dir() or private.exists(): raise ValueError("Fresh capsule and absent private output required")
    private.mkdir(parents=True)

    claim=private/"supervisor.claim"
    with claim.open("x") as f:f.write(str(os.getpid()))
    status_path=private/"status.json"
    base=runtime_identity();write_json(private/"runtime-before.json",base)
    if base["upstream_commit"] != config["upstream_commit"]:
        raise RuntimeError("Unexpected upstream revision")
    if config["learning_seconds"] != 7200 or config["native_frame_budget"] != 1000000:
        raise ValueError("Export a newly versioned capsule before changing the declared budget")
    try:
        if Path(config["learner_python"]).absolute() != LOCAL / "venv/bin/python":
            raise ValueError("Explicitly select the existing shared main-venv Python")
        public_python = learner_runtime.prepare(capsule, config["learner_python"], config["codex_executable"], [
            ROOT / "research/jaxatari/scaffolds/common/runtime.py", private / "runtime-before.json",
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
    broker=Broker(capsule,private,deadline,config['native_frame_budget'], game=config['game'])
    status={"run_id":config['run_id'],"state":"starting_learner","started_at":utc(start),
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
            if not worked:time.sleep(0.25)
        timed_out=child.poll() is None
        if timed_out:stop_group(child)
        log.close();stderr.close()
        status.update(learner_exit_code=child.returncode,learning_budget_exhausted=timed_out,
                      learning_finished_at=utc(time.time()),budget=broker.status())
        # Freeze a copied single file. No live learner survives into evaluation.
        policy=capsule/"policy.py"
        if not policy.is_file() or policy.is_symlink() or policy.stat().st_size>200_000:
            raise RuntimeError("learner did not leave an eligible single-file policy.py")
        if runtime_identity()!=base:raise RuntimeError("trusted runtime changed during learning; final evaluation refused")
        if learner_runtime.python_identity(config["learner_python"]) != public_python["identity"]:
            raise RuntimeError("selected learner Python changed during learning")
        frozen=private/"frozen";frozen.mkdir(exist_ok=False)
        shutil.copyfile(policy,frozen/"policy.py")
        if (capsule/"LEARNING_REPORT.md").is_file():shutil.copyfile(capsule/"LEARNING_REPORT.md",frozen/"LEARNING_REPORT.md")
        source=(frozen/"policy.py").read_text()
        freeze={"policy_sha256":sha(frozen/"policy.py"),"runtime":base,"frozen_at":utc(time.time()),
                "learner_python":public_python["identity"],
                "learning_budget":broker.status(),"learner_exit_code":child.returncode,
                "information_contract":"public objects + own memory at evaluation; learning opaque clone probes; fresh context; no prior policy"}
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
                 "full_natural_episodes":sum(r.get('outcome')=='game_over' for r in results),
                 "guard_censored":sum(r.get('outcome')=='decision_guard' for r in results),
                 "completed_returns_mean":sum(values)/len(values) if values else None,
                 "completed_returns_median":(values[(len(values)-1)//2]+values[len(values)//2])/2 if values else None,
                 "finished_at":utc(time.time()),
                 "limitation":"Single independent-context coding run, JAX-specific public observation; no ALE equivalence claim. Censored episodes and interrupted learner status remain explicit."}
        if len(values)==20:summary['completed_returns_iqm']=sum(values[5:15])/10
        write_json(private/"result.json",summary)
        status.update(state=summary['status'],finished_at=summary['finished_at']);write_json(status_path,status)
    except BaseException as exc:
        if child:stop_group(child)
        status.update(state="failed",error=type(exc).__name__+": "+str(exc),finished_at=utc(time.time()))
        write_json(status_path,status)
        raise


if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--episode':
        _,_,policy,seed,output,limit,game=sys.argv
        final_episode(Path(policy).read_text(),int(seed),Path(output),int(limit), game=game)
    else:main()
