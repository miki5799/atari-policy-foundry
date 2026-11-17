"""Codex 0.160's `apply_patch` tool for the custom learner's `codex-0.160` profile.

The tool definition is Codex's freeform tool (`core/src/tools/handlers/apply_patch_spec.rs`,
`core/assets/tools/apply_patch.lark`). Patches are applied by the pinned Codex 0.160 executable
itself (`codex --codex-run-as-apply-patch PATCH`, `arg0/src/lib.rs`), which runs Codex's
`codex_apply_patch` library under the capsule Seatbelt, so parsing, matching and the success
text are Codex's own.

Codex first verifies the whole patch and changes nothing when verification fails
(`handlers/apply_patch.rs`, `invocation.rs`); the executable applies hunk by hunk. The
verification is restated here: parse errors and update errors come from a dry run of the same
executable on copies of the targeted files in a private scratch directory; duplicate targets
and unreadable delete targets are checked directly. A verified patch is applied in the capsule
and reported in Codex's exec output format (`tools/mod.rs` `format_exec_output_for_model`).
"""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import time

from ..sandbox_tools import SEATBELT, sandbox_profile, tool_environment
from .patch_tool import NAME, TOOL  # noqa: F401
from .unified_exec import POLICY_TOKENS, truncate_tokens

CODEX = Path.home() / '.codex/packages/app-server-daemon/releases/0.160.0-aarch64-apple-darwin/bin/codex'
CODEX_VERSION = 'codex-cli 0.160.0'
CODEX_SHA256 = '112fae7a5a1223e673c8a1791d32338f37df8b527ff1159bb8adac6c4dbf1b4b'
ARG1 = '--codex-run-as-apply-patch'  # CODEX_CORE_APPLY_PATCH_ARG1
MARKERS = {'*** Add File: ': 'add', '*** Delete File: ': 'delete', '*** Update File: ': 'update',
           '*** Move to: ': 'move'}
SECONDS = 60  # bound for one executable run; Codex applies in process without a timeout


def executable_identity():
    """The pinned Codex 0.160 executable, checked like the Codex backend's (`foundation_codex_context`)."""
    path = CODEX.resolve(strict=True)
    version = subprocess.check_output([str(path), '--version'], text=True, timeout=10,
                                      env={'PATH': '/usr/bin:/bin'}).strip()
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if version != CODEX_VERSION or digest != CODEX_SHA256:
        raise ValueError('apply_patch requires the pinned ' + CODEX_VERSION + ' executable at ' + str(CODEX))
    return {'path': str(path), 'version': version, 'sha256': digest}


def _rust_io_error(error):
    return f'{os.strerror(error.errno)} (os error {error.errno})' if error.errno else str(error)


def _targets(patch):
    """(kind, path) per hunk header line, in order; Codex's parser trims each line."""
    return [(kind, line.strip()[len(marker):]) for line in patch.splitlines()
            for marker, kind in MARKERS.items() if line.strip().startswith(marker)]


def _parse_message(text):
    """`ParseError`'s Display from the executable's stderr line (`lib.rs` `apply_patch_with_options`)."""
    line = text.rstrip('\n')
    if line.startswith('Invalid patch hunk on line '):
        number, _, message = line[len('Invalid patch hunk on line '):].partition(': ')
        return f'invalid hunk at line {number}, {message}'
    if line.startswith('Invalid patch: '):
        return 'invalid patch: ' + line[len('Invalid patch: '):]
    return None


def _format(exit_code, seconds, output):
    """`format_exec_output_for_model` with the catalog's 10,000-token truncation policy."""
    rounded = round(seconds, 1)
    wall = str(int(rounded)) if rounded == int(rounded) else repr(rounded)
    shown = truncate_tokens(output, POLICY_TOKENS)
    sections = [f'Exit code: {exit_code}', f'Wall time: {wall} seconds']
    if len(output.splitlines()) != len(shown.splitlines()):
        sections.append(f'Total output lines: {len(output.splitlines())}')
    return '\n'.join([*sections, 'Output:', shown])


class ApplyPatch:
    def __init__(self, capsule, profile, private, identity, executable):
        self.capsule, self.profile, self.executable = Path(capsule), profile, executable
        self.scratch_root = Path(private) / 'apply-patch-scratch'
        self.scratch_profile = Path(private) / 'apply-patch-scratch.sb'
        self.identity = identity
        self.count = 0

    def _run(self, profile, cwd, patch):
        started = time.monotonic()
        try:
            result = subprocess.run([SEATBELT, '-f', str(profile), self.executable, ARG1, patch], cwd=cwd,
                                    env=tool_environment(self.capsule), capture_output=True, timeout=SECONDS)
        except subprocess.TimeoutExpired as error:
            out = (error.stdout or b'') + (error.stderr or b'')
            return 1, out.decode('utf-8', 'replace'), time.monotonic() - started, b''
        output = result.stdout.decode('utf-8', 'replace') + result.stderr.decode('utf-8', 'replace')
        return result.returncode, output, time.monotonic() - started, result.stdout + result.stderr

    def _verify(self, patch):
        """None if Codex's verification passes, else its error message."""
        self.count += 1
        scratch = self.scratch_root / str(self.count)
        targets = _targets(patch)
        capsule = str(self.capsule)
        inside = lambda p: not Path(p).is_absolute() or Path(p).is_relative_to(capsule)
        relative = lambda p: os.path.relpath(p, capsule) if Path(p).is_absolute() else p
        # A dry run needs every path inside the capsule without `..` and no symbolic links;
        # otherwise only the direct checks apply and the sandbox bounds the real run.
        dry = all(inside(p) and '..' not in Path(relative(p)).parts and p for _, p in targets)
        if dry:
            for _, path in targets:
                source = self.capsule / relative(path)
                if any(part.is_symlink() for part in [source, *source.parents] if part.is_relative_to(capsule)):
                    dry = False
        if dry:
            try:
                scratch.mkdir(parents=True)
                if not self.scratch_profile.exists():
                    self.scratch_profile.write_text(sandbox_profile(self.scratch_root, self.identity)
                                                    + f'(allow file-read* (literal "{self.executable}"))\n')
                for kind, path in targets:
                    source = self.capsule / relative(path)
                    if kind in ('update', 'delete') and source.is_file():
                        copy = scratch / relative(path)
                        copy.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(source, copy)
                dry_patch = patch.replace(capsule + '/', str(scratch) + '/')
                code, output, _, _ = self._run(self.scratch_profile, scratch, dry_patch)
            finally:
                shutil.rmtree(scratch, ignore_errors=True)
            if code != 0 and (message := _parse_message(output)) is not None:
                return message
        seen = set()
        for kind, path in targets:
            if kind == 'move':
                continue
            resolved = os.path.normpath(os.path.join(capsule, path))
            if resolved in seen:
                return f'invalid patch: multiple operations target {resolved}'
            seen.add(resolved)
            if kind == 'delete':
                try:
                    with open(resolved, 'rb'):
                        pass
                    if os.path.isdir(resolved):
                        raise IsADirectoryError(21, 'Is a directory')
                except OSError as error:
                    return f'Failed to read {resolved}: {_rust_io_error(error)}'
        if dry and code != 0:
            return output.rstrip('\n').replace(str(scratch), capsule)
        return None

    def apply(self, patch):
        """(model text, captured bytes, transcript record) for one call."""
        if '\x00' in patch:
            return 'apply_patch handler received invalid patch input', b'', {'verified': False}
        failure = self._verify(patch)
        if failure is not None:
            text = 'apply_patch verification failed: ' + failure
            return text, b'', {'verified': False}
        code, output, seconds, raw = self._run(self.profile, self.capsule, patch)
        return _format(code, seconds, output), raw, {'verified': True, 'exit_code': code}
