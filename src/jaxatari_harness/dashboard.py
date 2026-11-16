"""Non-blocking loopback dashboard lookup, cold start, and deep-link opening."""
from __future__ import annotations

import json
import logging
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser

from . import storage

DEFAULT_DASHBOARD_URL = "http://127.0.0.1:8765"
LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
logger = logging.getLogger(__name__)


def _warn(message):
    logger.warning("%s", message)
    if not logging.getLogger().handlers and not logger.handlers:
        print(f"Warning: {message}", file=sys.stderr)


def _operations_config(root):
    path = Path(root) / ".local/jaxatari/operations.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _validate_loopback(url):
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or parsed.hostname not in LOOPBACK_HOSTS:
        raise ValueError(f"Dashboard URL must target loopback: {url}")
    return url.rstrip("/")


def dashboard_settings(root):
    """Resolve operational dashboard settings outside scientific recipes."""
    root = Path(root).resolve()
    ops = _operations_config(root)
    env_open = os.environ.get("JAXATARI_DASHBOARD_OPEN")
    enabled = ops.get("dashboard_open", True)
    if env_open is not None:
        enabled = env_open.strip().lower() not in ("0", "false", "no", "off")
    url = os.environ.get("JAXATARI_DASHBOARD_URL") or ops.get("dashboard_url") or DEFAULT_DASHBOARD_URL
    repo = ops.get("dashboard_repo") or str(root.parent / "dashboard-atari-learner")
    return {
        "enabled": bool(enabled),
        "url": _validate_loopback(url),
        "repo": Path(repo),
    }


def resolve_catalog_key(run_id, *, directory=None, repository=None):
    """Resolve the authoritative run key from .runs/index.json."""
    if repository is not None and (Path(repository) / ".runs/index.json").is_file():
        root = Path(repository).resolve()
    else:
        root = storage.install_root(repository or directory)
    index_path = root / ".runs/index.json"
    index = json.loads(index_path.read_text())
    if index.get("schema") != "foundry-run-index-v1" or not isinstance(index.get("records"), list):
        raise ValueError("Invalid shared run catalog")
    expected_dir = str(Path(directory).resolve()) if directory is not None else None
    matches = [
        row for row in index["records"]
        if isinstance(row, dict) and row.get("run_id") == run_id
        and (expected_dir is None or row.get("current_path") in (expected_dir, str(directory)))
    ]
    if len(matches) != 1:
        raise ValueError(f"Run catalog key unavailable or ambiguous for {run_id}")
    key = matches[0].get("catalog_id") or matches[0].get("run_id")
    if not isinstance(key, str) or not key:
        raise ValueError(f"Empty catalog key for {run_id}")
    return root, key


def _is_reachable(url, timeout=0.5):
    try:
        with urllib.request.urlopen(url + "/", timeout=timeout) as response:
            return 200 <= response.status < 500
    except urllib.error.HTTPError as error:
        return 200 <= error.code < 500
    except (urllib.error.URLError, OSError, ValueError):
        return False


def _start_local_dashboard(root, repo):
    server = Path(repo) / "server.py"
    if not server.is_file():
        raise FileNotFoundError(f"Dashboard server not found: {server}")
    log_path = Path(root) / ".local/jaxatari/dashboard.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as log:
        subprocess.Popen(
            [sys.executable, str(server)],
            cwd=str(repo),
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )


def _open_browser(url, opener):
    opened = opener(url)
    if opened is False:
        _warn(f"Browser did not report opening dashboard link: {url}")


def open_run_dashboard(run_id, *, directory=None, repository=None,
                       wait=False, timeout_seconds=5.0, opener=None,
                       starter=None):
    """Best-effort deep link open for a started run; never raises or blocks."""
    try:
        root, catalog_key = resolve_catalog_key(run_id, directory=directory, repository=repository)
        settings = dashboard_settings(root)
        if not settings["enabled"]:
            return None
        base_url = settings["url"]
        deep_link = f"{base_url}/?run={urllib.parse.quote(catalog_key, safe='')}"
    except Exception as error:
        _warn(f"Dashboard lookup failed for {run_id}: {error}")
        return None

    open_fn = opener or webbrowser.open_new_tab
    start_fn = starter or _start_local_dashboard

    def worker():
        try:
            if _is_reachable(base_url):
                _open_browser(deep_link, open_fn)
                return
            start_fn(root, settings["repo"])
            deadline = time.monotonic() + max(0.2, float(timeout_seconds))
            while time.monotonic() < deadline:
                if _is_reachable(base_url, timeout=0.3):
                    _open_browser(deep_link, open_fn)
                    return
                time.sleep(0.2)
            _warn(f"Dashboard did not become ready at {base_url} within {timeout_seconds}s")
        except Exception as error:
            _warn(f"Dashboard open failed for {run_id}: {error}")

    thread = threading.Thread(target=worker, name=f"dashboard-{run_id}", daemon=True)
    thread.start()
    if wait:
        thread.join(timeout=timeout_seconds + 2.0)
    return thread
