"""Ephemeral invocation used by the tool-free search generator."""
import json
from pathlib import Path

DISABLED_FEATURES = (
    "plugins", "remote_plugin", "apps", "hooks", "multi_agent",
    "image_generation", "computer_use", "browser_use", "goals",
)


def launch(config, capsule, private, public_python, context):
    command = [config["codex_executable"], "exec", "--ignore-user-config", "--ignore-rules",
               "--ephemeral", "--skip-git-repo-check", "-C", str(capsule),
               "-c", 'approval_policy="never"', "-c", 'web_search="disabled"',
               "-c", "project_doc_max_bytes=0", *public_python["cli_options"],
               *context["cli_options"], "-c", "model=" + json.dumps(config["model"]),
               "-c", "model_reasoning_effort=" + json.dumps(config["reasoning_effort"]),
               "--json", "--output-last-message", str(Path(private) / "learner-final.txt"), "-"]
    environment = dict(context["environment"], **public_python["environment"])
    return command, environment
