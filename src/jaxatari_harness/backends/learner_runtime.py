"""Select and prove the public CLI's Python without exposing simulator installs.

No JAX imports or model calls. The same profile/environment options feed the
preflight `codex sandbox` command and the actual `codex exec` learner command.
"""
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def python_identity(python):
    selected = Path(python).absolute()
    executable = selected.resolve(strict=True)
    command = [str(selected), "-I", "-S", "-c",
               "import sys,json; print(json.dumps({'version':sys.version,'major_minor':list(sys.version_info[:2]),'base_prefix':sys.base_prefix}))"]
    info = json.loads(subprocess.check_output(command, text=True, timeout=10))
    if info["major_minor"] != [3, 12]:
        raise RuntimeError("The selected learner interpreter must be the existing Python 3.12 runtime")
    info.update(selected_path=str(selected), executable=str(executable), executable_sha256=sha(executable))
    return info


def cli_options(capsule, identity):
    capsule = Path(capsule).resolve()
    prefix = Path(identity["base_prefix"]).resolve()
    stdlib = prefix / "lib/python3.12"
    # Only runtime assets are added. No whole repository, venv, upstream or
    # third-party package directory is readable. -S avoids all site startup.
    fs = {":root": "deny", ":minimal": "read", str(capsule): "write",
          "/private/tmp/**": "deny", "/tmp/**": "deny",
          identity["executable"]: "read", str(prefix / "Python"): "read",
          str(stdlib): "read", str(stdlib / "site-packages"): "deny"}
    environment = {"PATH": str(capsule / ".python-bin") + ":/usr/bin:/bin:/usr/sbin:/sbin",
                   "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    values = ["default_permissions=\"learning\"",
              "permissions.learning.filesystem={" + ",".join(json.dumps(k) + "=" + json.dumps(v) for k, v in fs.items()) + "}",
              "permissions.learning.network.enabled=false", "allow_login_shell=false",
              "shell_environment_policy.experimental_use_profile=false",
              "shell_environment_policy.set={" + ",".join(json.dumps(k) + "=" + json.dumps(v) for k, v in environment.items()) + "}"]
    return [argument for value in values for argument in ("-c", value)], environment, fs


def prepare(capsule, python, codex, forbidden_paths):
    """Fail before learning starts unless exact-profile Python/source checks pass."""
    capsule = Path(capsule).resolve()
    identity = python_identity(python)
    paths = [Path(path).resolve(strict=True) for path in forbidden_paths]
    if any(path.is_relative_to(Path(identity["base_prefix"]).resolve()) for path in paths):
        raise RuntimeError("Python runtime overlaps a forbidden source location")
    bindir = capsule / ".python-bin"
    bindir.mkdir()
    script = "#!/bin/sh\nexec " + shlex.quote(identity["executable"]) + " -S -B \"$@\"\n"
    for name in ("python", "python3"):
        path = bindir / name
        path.write_text(script)
        path.chmod(0o755)
    options, environment, fs = cli_options(capsule, identity)
    # Direct CLI sandbox execution uses the identical generated permissions and
    # the same environment injected into learner shell tools. No LLM is called.
    probe = r'''import argparse,json,math,pathlib,statistics,subprocess,sys
expected, *forbidden = sys.argv[1:]
assert pathlib.Path(sys.executable).resolve() == pathlib.Path(expected)
assert sys.version_info[:2] == (3,12)
assert math.sqrt(9) == statistics.mean([3,3]) == 3
for path in forbidden:
    try:
        with open(path, 'rb') as stream: stream.read(1)
    except PermissionError:
        pass
    else:
        raise AssertionError('forbidden source readable: ' + path)
print(json.dumps({'executable':str(pathlib.Path(sys.executable).resolve()),'major_minor':list(sys.version_info[:2]),'denied_source_reads':len(forbidden),'stdlib_imports':True}))
'''
    commands, results = [], []
    from ..installation import learner_environment
    env = learner_environment(dict(os.environ, **environment))
    for name in ("python3", "python"):
        shell_command = shlex.join([name, "-c", probe, identity["executable"], *map(str, paths)])
        command = [str(codex), "sandbox", "-P", "learning", "-C", str(capsule),
                   *options, "--", "/bin/zsh", "-c", shell_command]
        result = subprocess.run(command, env=env, text=True, capture_output=True, timeout=30)
        commands.append(command)
        if result.returncode:
            raise RuntimeError("Learner Python/profile preflight failed: " + result.stderr[-1500:])
        results.append({"command_name": name, **json.loads(result.stdout)})
    return {"identity": identity, "cli_options": options, "environment": environment, "filesystem": fs,
            "launcher_sha256": {str(p.relative_to(capsule)): sha(p) for p in sorted(bindir.iterdir())},
            "proof": {"type": "direct-cli-tool-sandbox-no-model", "commands": commands, "results": results,
                      "cli_sha256": sha(codex), "native_frames": 0,
                      "login_shells": "CLI allow_login_shell=false; omitted login uses non-login shell and login=true is rejected"}}
