"""Conservative static check for capabilities forbidden to reported artifacts."""

from __future__ import annotations

import argparse
import ast
from pathlib import Path


FORBIDDEN_ATTRIBUTES = {
    "clone_state",
    "restore_state",
    "cloneState",
    "restoreState",
    "cloneSystemState",
    "restoreSystemState",
    "getRAM",
    "get_ram",
    "ram",
}
FORBIDDEN_IMPORT_PREFIXES = (
    "ale_py",
    "gymnasium",
    "ocatari",
    "seaquest_experiment.infrastructure",
)


def audit(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(), filename=str(path))
    violations = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr in FORBIDDEN_ATTRIBUTES:
            violations.append(f"line {node.lineno}: forbidden attribute {node.attr}")
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith(FORBIDDEN_IMPORT_PREFIXES):
                    violations.append(
                        f"line {node.lineno}: forbidden import {alias.name}"
                    )
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if module.startswith(FORBIDDEN_IMPORT_PREFIXES):
                violations.append(f"line {node.lineno}: forbidden import {module}")
    return violations


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("paths", nargs="+", type=Path)
    args = parser.parse_args()
    failures = []
    for path in args.paths:
        failures.extend(f"{path}: {item}" for item in audit(path))
    if failures:
        raise SystemExit("\n".join(failures))
    print(f"artifact audit passed for {len(args.paths)} file(s)")


if __name__ == "__main__":
    main()
