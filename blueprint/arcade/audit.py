"""Static capability audit for reported artifacts."""

from __future__ import annotations

import argparse
import ast
from pathlib import Path


FORBIDDEN_ATTRIBUTES = {
    "clone_state", "restore_state", "cloneState", "restoreState",
    "cloneSystemState", "restoreSystemState",
    "getRAM", "get_ram", "ram", "telemetry", "lives",
}
FORBIDDEN_IMPORT_PREFIXES = (
    "ale_py",
    "gymnasium",
    "ocatari",
    "arcade.infrastructure",
    "arcade.probes",
    "arcade.object_env",
    "arcade.life",
    "arcade.forensics",
)
ALLOWED_IMPORTS = ("arcade.contracts",)


def audit(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(), filename=str(path))
    violations: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr in FORBIDDEN_ATTRIBUTES:
            violations.append(f"line {node.lineno}: forbidden attribute {node.attr}")
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith(FORBIDDEN_IMPORT_PREFIXES) and not alias.name.startswith(ALLOWED_IMPORTS):
                    violations.append(f"line {node.lineno}: forbidden import {alias.name}")
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if module.startswith(FORBIDDEN_IMPORT_PREFIXES) and not module.startswith(ALLOWED_IMPORTS):
                violations.append(f"line {node.lineno}: forbidden import {module}")
    return violations


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", type=Path)
    args = parser.parse_args()
    failures = [f"{p}: {v}" for p in args.paths for v in audit(p)]
    if failures:
        raise SystemExit("\n".join(failures))
    print(f"artifact audit passed for {len(args.paths)} file(s)")


if __name__ == "__main__":
    main()
