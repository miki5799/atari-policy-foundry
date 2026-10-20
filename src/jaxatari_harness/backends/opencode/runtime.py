"""Pinned OpenCode host adapter; every model tool executes behind Seatbelt.

Host auth/config/plugin files never enter the tool's environment or readable
roots. This module has no JAX dependency and can be tested with zero game frames.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import selectors
import shlex
import signal
import subprocess
import sys
import time
import uuid

VERSION = "1.18.30"
TOOL_OUTPUT_LIMIT = 2 * 1024 * 1024


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def python_identity(python):
    executable = Path(python).resolve(strict=True)
    value = json.loads(subprocess.check_output(
        [str(executable), "-I", "-S", "-c",
         "import sys,json;print(json.dumps({'version':sys.version,'base_prefix':sys.base_prefix}))"],
        env={"PATH": "/usr/bin:/bin", "LANG": "C"}, text=True, timeout=10))
    value.update(executable=str(executable), executable_sha256=sha(executable))
    if not value["version"].startswith("3.12."):
        raise ValueError("Existing selected Python 3.12 required")
    return value


def sandbox_profile(capsule, identity):
    capsule = Path(capsule).resolve(strict=True)
    prefix = Path(identity["base_prefix"]).resolve(strict=True)
    q = lambda p: json.dumps(str(p))
    return "\n".join([
        "(version 1)", "(deny default)",
        "(allow process-exec)", "(allow process-fork)",
        "(allow signal (target same-sandbox))", "(allow sysctl-read)",
        "(allow process-info* (target same-sandbox))",
        '(allow mach-lookup (global-name "com.apple.system.opendirectoryd.libinfo"))',
        '(allow file-map-executable)',
        '(allow file-read-metadata)',
        '(allow file-read* (literal "/"))',
        '(allow file-read* (subpath "/System") (subpath "/private/var/db/dyld") (subpath "/usr/lib") (subpath "/bin") (subpath "/usr/bin"))',
        '(allow file-read* (literal "/dev/null") (literal "/dev/urandom") (literal "/dev/random"))',
        '(allow file-write* (literal "/dev/null"))',
        f'(allow file-read* (subpath {q(prefix)}))',
        f'(deny file-read* (subpath {q(prefix / "lib/python3.12/site-packages")}))',
        f'(allow file-read* file-write* (subpath {q(capsule)}))',
        '(deny network*)',
    ]) + "\n"


def tool_environment(capsule):
    return {"PATH": str(Path(capsule) / ".python-bin") + ":/usr/bin:/bin",
            "HOME": str(capsule), "TMPDIR": str(Path(capsule) / ".tmp"),
            "LANG": "C.UTF-8", "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1"}


def process_snapshot():
    rows=subprocess.check_output(["/bin/ps","-axo","pid=,ppid=,lstart="],text=True,
                                 env={"PATH":"/usr/bin:/bin","LC_ALL":"C"},timeout=5)
    return {int(parts[0]):{"parent":int(parts[1]),"birth":" ".join(parts[2:])}
            for line in rows.splitlines() if len(parts:=line.split()) >= 7}


def observe_descendants(record):
    snapshot=process_snapshot()
    identities=record.get("births",{})
    live={int(pid) for pid,birth in identities.items()
          if int(pid) in snapshot and snapshot[int(pid)]["birth"]==birth}
    while True:
        more={pid for pid,item in snapshot.items() if item["parent"] in live}
        if more <= live: break
        live |= more
    record["pids"]=sorted(live)
    record["births"]={str(pid):snapshot[pid]["birth"] for pid in live}
    return record


def kill_registered(record):
    record=observe_descendants(dict(record))
    # Verify each birth again immediately before signalling. A stale PID must
    # never become authority over a newly created, unrelated host process.
    for pid in sorted(record["pids"],reverse=True):
        if pid <= 1 or pid == os.getpid(): continue
        current=process_snapshot().get(pid)
        if not current or current["birth"] != record["births"][str(pid)]: continue
        try: os.kill(pid,signal.SIGKILL)
        except ProcessLookupError: pass
    # Each group member observed above was killed by verified identity. Avoid
    # killpg on an old numeric group ID after its leader exits or is reused.


def cleanup_tools(manifest):
    """Kill registered groups and observed descendants, including ordinary setsid.

    A deliberately fast double-fork that exits before observation is not a
    kernel-container guarantee. Any survivor retains the immutable Seatbelt
    restriction and cannot access the private freeze, runtime, auth or evaluator.
    """
    path=Path(manifest["host"])/"active-tools"
    results=[]
    for record_path in path.glob("*.json"):
        record=json.loads(record_path.read_text())
        kill_registered(record)
        results.append(record)
        record_path.unlink(missing_ok=True)
    return results


def execute_tool(descriptor, request):
    if set(request) - {"command", "timeout_ms", "max_output_chars"}:
        raise ValueError("unexpected shell request fields")
    command = request.get("command")
    if not isinstance(command, str) or not command or len(command.encode()) > 200_000:
        raise ValueError("command must be a nonempty string, at most 200 KB")
    timeout = request.get("timeout_ms", 10000)
    limit = request.get("max_output_chars", 40000)
    if type(timeout) is not int or not 1 <= timeout <= 120000:
        raise ValueError("timeout_ms must be 1..120000")
    if type(limit) is not int or not 100 <= limit <= 100000:
        raise ValueError("max_output_chars must be 100..100000")
    identity = descriptor["identity"]
    if sha(identity["executable"]) != identity["executable_sha256"]:
        raise RuntimeError("selected learner Python changed")
    profile = Path(descriptor["profile"])
    if sha(profile) != descriptor["profile_sha256"]:
        raise RuntimeError("sandbox profile changed")
    if sha(__file__) != descriptor["adapter_sha256"]:
        raise RuntimeError("trusted adapter changed")
    start = time.monotonic()
    process = subprocess.Popen(
        ["/usr/bin/sandbox-exec", "-f", str(profile), "/bin/sh", "-c", command],
        cwd=descriptor["capsule"], env=tool_environment(descriptor["capsule"]),
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        start_new_session=True, close_fds=True)
    registry=Path(descriptor["active_tools_dir"])
    registry.mkdir(exist_ok=True)
    active_path=registry/(uuid.uuid4().hex+".json")
    initial=process_snapshot().get(process.pid)
    active={"adapter_pid":os.getpid(),"pgid":process.pid,"pids":[process.pid],
            "births":{str(process.pid):initial["birth"]} if initial else {}}
    active_path.write_text(json.dumps(active))
    chunks = bytearray()
    timed_out = overflow = False
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ)
            while selector.get_map():
                observe_descendants(active)
                temp=active_path.with_suffix(".tmp")
                temp.write_text(json.dumps(active));temp.replace(active_path)
                if time.monotonic() - start > timeout / 1000:
                    timed_out = True
                    break
                for key, _ in selector.select(.05):
                    block = os.read(key.fd, 65536)
                    if not block:
                        selector.unregister(key.fileobj)
                    else:
                        chunks.extend(block)
                        if len(chunks) > TOOL_OUTPUT_LIMIT:
                            overflow = True
                            break
                if overflow:
                    break
                if process.poll() is not None:
                    kill_registered(active)
    finally:
        try: process.wait(timeout=.1)
        except subprocess.TimeoutExpired: pass
        kill_registered(active)
        process.wait(timeout=5)
        process.stdout.close()
        active_path.unlink(missing_ok=True)
    text = bytes(chunks[:TOOL_OUTPUT_LIMIT]).decode("utf-8", "replace")
    record = {"command": command, "exitCode": process.returncode, "timedOut": timed_out,
              "outputLimitExceeded": overflow, "elapsed_seconds": time.monotonic()-start,
              "output": text}
    trace = Path(descriptor["tool_trace_dir"])
    trace.mkdir(exist_ok=True)
    name = uuid.uuid4().hex + ".json"
    (trace/name).write_text(json.dumps(record, ensure_ascii=False)+"\n")
    shown = text[:limit]
    truncated = len(text) > limit or overflow
    if truncated:
        shown += "\n[Output truncated; reduce your query or write/read a capsule artifact.]"
    return {"output": shown, "exitCode": process.returncode, "timedOut": timed_out,
            "truncated": truncated, "elapsed_seconds": record["elapsed_seconds"]}


def clean_host_environment(host, config_path):
    """Construct, never copy, an environment. In particular no provider API keys."""
    host = Path(host).resolve()
    return {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "HOME": str(host/"home"),
            "XDG_CONFIG_HOME": str(host/"config"), "XDG_DATA_HOME": str(host/"data"),
            "XDG_CACHE_HOME": str(host/"cache"), "XDG_STATE_HOME": str(host/"state"),
            "TMPDIR": str(host/"tmp"), "LANG": "en_US.UTF-8",
            "OPENCODE_CONFIG": str(config_path), "OPENCODE_DISABLE_PROJECT_CONFIG": "1",
            "OPENCODE_DISABLE_CLAUDE_CODE": "1", "OPENCODE_DISABLE_EXTERNAL_SKILLS": "1",
            "OPENCODE_DISABLE_AUTOUPDATE": "1", "OPENCODE_DISABLE_MODELS_FETCH": "1",
            "OPENCODE_DISABLE_LSP_DOWNLOAD": "1", "OPENCODE_DISABLE_TERMINAL_TITLE": "1",
            "OPENCODE_EXPERIMENTAL_DISABLE_FILEWATCHER": "1",
            "OPENCODE_EXPERIMENTAL_NATIVE_LLM": "0", "OPENCODE_EXPERIMENTAL_WEBSOCKETS": "0",
            "OPENCODE_EXPERIMENTAL_CODE_MODE": "0", "OPENCODE_CLIENT": "research"}


def prepare(capsule, python, opencode, host, *, model="openai/gpt-5.6-sol", effort="xhigh",
            extra_plugin=None, extra_tools=(), agent_prompt=None, context_profile="legacy",
            native_contract=None, initial_artifact_hashes=None):
    """No auth reads, model calls, games, or automatic learner start."""
    if model not in ("openai/gpt-5.6-sol", "openai/gpt-5.6-terra", "openai/gpt-5.6-luna"):
        raise ValueError("Unsupported frozen research model")
    if effort != "xhigh": raise ValueError("This study pins xhigh")
    # Integrated Journal hooks are the separate 73f2f88 source treatment.
    if context_profile not in ("full", "compact", "legacy", "integrated"): raise ValueError("Unknown context profile")
    capsule = Path(capsule).resolve(strict=True)
    host = Path(host).resolve()
    if host.is_relative_to(capsule) or capsule.is_relative_to(host):
        raise ValueError("host and capsule must be disjoint")
    if sys.platform != "darwin":
        raise RuntimeError("Seatbelt on macOS required; no fallback")
    identity = python_identity(python)
    executable = Path(opencode).resolve(strict=True)
    actual = subprocess.check_output([str(executable), "--version"],text=True,timeout=10).strip()
    if actual != VERSION:
        raise ValueError("OpenCode version mismatch: " + actual)
    host.mkdir(parents=True, exist_ok=True)
    for sub in ("home", "config", "data", "cache", "state", "tmp", "tool-traces", "active-tools"):
        (host/sub).mkdir(exist_ok=True)
    bindir = capsule/".python-bin"
    bindir.mkdir(exist_ok=True)
    (capsule/".tmp").mkdir(exist_ok=True)
    for name in ("python", "python3"):
        target = bindir/name
        target.write_text("#!/bin/sh\nexec " + shlex.quote(identity["executable"]) + ' -S -B "$@"\n')
        target.chmod(0o755)
    profile = host/"learner.sb"
    profile.write_text(sandbox_profile(capsule, identity))
    descriptor = {"capsule":str(capsule),"profile":str(profile),"profile_sha256":sha(profile),
                  "adapter":str(Path(__file__).resolve()),"adapter_sha256":sha(__file__),
                  "identity":identity,"tool_trace_dir":str(host/"tool-traces"),"active_tools_dir":str(host/"active-tools")}
    descriptor_path = host/"transport.json"
    descriptor_path.write_text(json.dumps(descriptor,indent=2)+"\n")
    plugin_path = host/"research-plugin.mjs"
    template = Path(__file__).with_name("plugin.mjs").read_text()
    tools = ["capsule_shell", *extra_tools]
    if len(tools) != len(set(tools)):
        raise ValueError("duplicate tool name")
    plugin_source = template.replace("__TRANSPORT_SETTINGS__", json.dumps({
        "python":identity["executable"],"adapter":descriptor["adapter"],
        "model":model.split("/",1)[1],"effort":effort,"context_profile":context_profile,
        "bridge_contract":native_contract,"initial_artifact_hashes":initial_artifact_hashes or {},
        "descriptor":str(descriptor_path),"tools":tools,
        "request_audit":str(Path(__file__).with_name("request_audit.mjs").resolve()),
        "request_audit_dir":str(host/"responses"),
        "extra_plugin":str(Path(extra_plugin).resolve()) if extra_plugin else None,
        "trace":str(host/"plugin-events.jsonl")}))
    plugin_path.write_text(plugin_source)
    permission = {"*":"deny",**{name:"allow" for name in tools}}
    agent = {"mode":"primary","model":model,"variant":effort,
             "permission":permission,"description":"Independent public-observation policy discovery."}
    if agent_prompt:
        agent["prompt"] = agent_prompt
    config = {"$schema":"https://opencode.ai/config.json","model":model,
              "default_agent":"research","autoupdate":False,"share":"disabled",
              "plugin":[plugin_path.as_uri()],"permission":permission,
              "agent":{"research":agent},"mcp":{},"instructions":[],
              "lsp":False,"formatter":False,"compaction":{"auto":True,"prune":False},
              "provider":{"openai":{"models":{model.split("/",1)[1]:{"variants":{effort:{"reasoningEffort":effort}}}}}}}
    config_path=host/"opencode.json"
    config_path.write_text(json.dumps(config,indent=2)+"\n")
    manifest = {"model":model,"reasoning_effort":effort,"context_profile":context_profile,"opencode_executable":str(executable),"opencode_version":actual,
                "opencode_sha256":sha(executable),"host":str(host),"capsule":str(capsule),
                "identity":identity,"environment":clean_host_environment(host,config_path),
                "config":str(config_path),"descriptor":str(descriptor_path),"expected_tools":tools,
                "files":{str(p):sha(p) for p in (profile,descriptor_path,plugin_path,config_path,Path(__file__),Path(identity["executable"]),Path(__file__).with_name("plugin.mjs"),Path(__file__).with_name("request_audit.mjs"))}}
    if extra_plugin:
        for path in Path(extra_plugin).resolve().parent.iterdir():
            if path.is_file() and path.suffix in (".mjs",".py"):
                manifest["files"][str(path)]=sha(path)
    (host/"adapter-manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    return manifest


def assert_catalog(manifest):
    result = subprocess.run([manifest["opencode_executable"],"debug","agent","research"],
                            cwd=manifest["capsule"],env=manifest["environment"],
                            capture_output=True,text=True,timeout=120)
    (Path(manifest["host"])/"catalog-preflight.stdout").write_text(result.stdout)
    (Path(manifest["host"])/"catalog-preflight.stderr").write_text(result.stderr)
    if result.returncode:
        raise RuntimeError("OpenCode catalog preflight failed; see private stderr")
    value=json.loads(result.stdout)
    actual=sorted(k for k,v in value["tools"].items() if v)
    if actual != sorted(manifest["expected_tools"]):
        raise RuntimeError("Unexpected model tool catalog: " + repr(actual))
    return {"enabled_tools":actual,"zero_model_calls":True}


def verify_manifest(manifest):
    if sha(manifest["opencode_executable"]) != manifest["opencode_sha256"]:
        raise RuntimeError("OpenCode binary changed")
    for path,digest in manifest["files"].items():
        if sha(path) != digest:
            raise RuntimeError("OpenCode adapter freeze changed: "+path)


def command(manifest, prompt, title):
    verify_manifest(manifest)
    return [manifest["opencode_executable"],"run","--agent","research","--format","json",
            "--title",title,prompt]


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--tool",type=Path,required=True)
    args=parser.parse_args()
    try:
        request=json.loads(sys.stdin.read(250000))
        print(json.dumps(execute_tool(json.loads(args.tool.read_text()),request)))
    except Exception as exc:
        print(json.dumps({"output":type(exc).__name__+": "+str(exc),"exitCode":1,"timedOut":False,"truncated":False}))
        raise SystemExit(1)
