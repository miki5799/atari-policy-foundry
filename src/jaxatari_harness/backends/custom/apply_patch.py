"""Codex 0.160's `apply_patch` for the custom learner's Codex profiles.

Contains code ported from OpenAI Codex 0.160.0 (`codex-rs`, Apache-2.0; see `LICENSE-codex` and
`NOTICE` in this directory), modified for this harness:

- `core/src/tools/handlers/apply_patch.rs` (`handle_call`, `execute_verified_patch`): parse
  first, then verify, then apply; the error texts.
- `apply-patch/src/invocation.rs` (`try_verify_apply_patch_args`): every hunk is checked in
  order against the files as they are before the patch: a repeated target is an error, an
  added file needs nothing, a deleted file must be readable as text, an updated file must
  accept its chunks. The first failing hunk is reported and nothing is changed.
- `apply-patch/src/parser.rs`, `streaming_parser.rs`: the hunk boundaries (`*** Add File: `,
  `*** Delete File: `, `*** Update File: ` on a trimmed line; inside an update hunk on a line
  trimmed at its end only) and the lenient heredoc form.
- `core/src/tools/events.rs` (`ToolEmitter::finish`), `core/src/tools/mod.rs`
  (`format_exec_output_for_model`): the exec-style result text; a nonzero exit is an error.
- `core/src/tools/context.rs` (`ApplyPatchToolOutput::code_mode_result`): `{}` for code mode.

Parsing, line matching, the update errors and the application itself are Codex's own code: the
pinned Codex 0.160 executable run as `apply_patch` (its arg0 entry, `arg0/src/lib.rs`, reading the
patch from stdin) under the capsule's Seatbelt profile. Parse errors come from a run in an empty
private scratch directory, update errors from one run per update hunk on a scratch copy of that
one file. The copies are read by a process under the capsule profile, so verification sees exactly
the files the model may read. Like Codex, there is no time limit.
"""
import base64
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import time

from ..sandbox_tools import SEATBELT, sandbox_profile, tool_environment
from .patch_tool import NAME, TOOL  # noqa: F401
from .unified_exec import POLICY_TOKENS, rust_line_count, truncate_tokens

# The learners' Codex: the official 0.160.0 release installed by tools/install_codex.sh into the
# installation root, never the desktop app's or a personal Codex installation.
CODEX_RELEASE = '.local/codex/packages/standalone/releases/0.160.0-aarch64-apple-darwin/bin/codex'


def codex_path():
    from ...storage import install_root
    return install_root() / CODEX_RELEASE
CODEX_VERSION = 'codex-cli 0.160.0'
CODEX_SHA256 = '112fae7a5a1223e673c8a1791d32338f37df8b527ff1159bb8adac6c4dbf1b4b'
ARG0 = 'apply_patch'  # APPLY_PATCH_ARG0: the executable reads the patch from stdin
BEGIN, END = '*** Begin Patch', '*** End Patch'
MARKERS = {'*** Add File: ': 'add', '*** Delete File: ': 'delete', '*** Update File: ': 'update'}
MOVE = '*** Move to: '
ENVIRONMENT = '*** Environment ID:'
READER = '''import base64, json, os, sys
out = []
for path in sys.argv[1:]:
    try:
        with open(path, 'rb') as handle:
            out.append({'data': base64.b64encode(handle.read()).decode()})
    except OSError as error:
        out.append({'errno': error.errno})
sys.stdout.write(json.dumps(out))
'''


def executable_identity():
    """The pinned Codex 0.160 executable, checked like the Codex backend's (`foundation_codex_context`)."""
    path = codex_path().resolve(strict=True)
    version = subprocess.check_output([str(path), '--version'], text=True, timeout=10,
                                      env={'PATH': '/usr/bin:/bin'}).strip()
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if version != CODEX_VERSION or digest != CODEX_SHA256:
        raise ValueError('apply_patch requires the pinned ' + CODEX_VERSION + ' executable at ' + str(codex_path()) + ' (run tools/install_codex.sh)')
    return {'path': str(path), 'version': version, 'sha256': digest}


def entry_point(private):
    """The `apply_patch` name under which the pinned executable dispatches to its patch tool."""
    return Path(private) / 'apply-patch-bin' / ARG0


def install_entry_point(private, executable):
    link = entry_point(private)
    link.parent.mkdir(exist_ok=True)
    if link.is_symlink() or link.exists():
        link.unlink()
    link.symlink_to(executable)
    return link


def _io_error(errno):
    return f'{os.strerror(errno)} (os error {errno})'  # std::io::Error's Display for OS errors


def _rust_lines(text):
    """`str::lines()`."""
    lines = text.split('\n')
    if lines and lines[-1] == '':
        lines.pop()
    return [line[:-1] if line.endswith('\r') else line for line in lines]


def _patch_lines(patch):
    """The lines between the boundary markers (`parse_patch_text`, lenient mode)."""
    lines = _rust_lines(patch.strip())
    if lines and lines[0].strip() != BEGIN and len(lines) >= 4 and lines[0] in ('<<EOF', "<<'EOF'", '<<"EOF"') \
            and lines[-1].endswith('EOF'):
        lines = lines[1:-1]
    return lines[1:-1]


def hunks(patch):
    """(kind, path, move path, lines) per hunk of a patch that parses."""
    result, update = [], False
    for line in _patch_lines(patch):
        header = line.rstrip() if update else line.strip()
        kind = next(((k, header[len(m):]) for m, k in MARKERS.items() if header.startswith(m)), None)
        if kind is not None:
            result.append([kind[0], kind[1], None, [line]])
            update = kind[0] == 'update'
        elif result:
            if update and result[-1][2] is None and len(result[-1][3]) == 1 and line.rstrip().startswith(MOVE):
                result[-1][2] = line.rstrip()[len(MOVE):]
            result[-1][3].append(line)
    return result


def _parse_message(text):
    """`ParseError`'s Display from the executable's stderr line (`lib.rs` `apply_patch_with_options`)."""
    line = text.rstrip('\n')
    if line.startswith('Invalid patch hunk on line '):
        number, _, message = line[len('Invalid patch hunk on line '):].partition(': ')
        return f'invalid hunk at line {number}, {message}'
    if line.startswith('Invalid patch: '):
        return 'invalid patch: ' + line[len('Invalid patch: '):]
    return None


def format_exec_output(exit_code, seconds, output):
    """`format_exec_output_for_model` with the catalog's 10,000-token truncation policy."""
    rounded = round(seconds, 1)
    wall = str(int(rounded)) if rounded == int(rounded) else repr(rounded)
    shown = truncate_tokens(output, POLICY_TOKENS)
    sections = [f'Exit code: {exit_code}', f'Wall time: {wall} seconds']
    if rust_line_count(output) != rust_line_count(shown):
        sections.append(f'Total output lines: {rust_line_count(output)}')
    return '\n'.join([*sections, 'Output:', shown])


class ApplyPatch:
    def __init__(self, capsule, profile, private, identity, executable):
        self.capsule, self.profile, self.executable = Path(capsule), profile, executable
        self.entry = entry_point(private)
        self.scratch_root = Path(private) / 'apply-patch-scratch'
        self.scratch_profile = Path(private) / 'apply-patch-scratch.sb'
        self.identity = identity
        self.count = 0

    def _run(self, profile, cwd, patch):
        started = time.monotonic()
        result = subprocess.run([SEATBELT, '-f', str(profile), str(self.entry)], cwd=cwd, input=patch.encode(),
                                env=tool_environment(self.capsule), capture_output=True)
        output = result.stdout.decode('utf-8', 'replace') + result.stderr.decode('utf-8', 'replace')
        return result.returncode, output, time.monotonic() - started, result.stdout + result.stderr

    def _read(self, paths):
        """Each path's bytes or errno, read under the capsule's Seatbelt profile."""
        if not paths:
            return []
        command = shlex.join([self.identity['executable'], '-S', '-B', '-c', READER, *paths])
        result = subprocess.run([SEATBELT, '-f', str(self.profile), '/bin/sh', '-c', command], cwd=self.capsule,
                                env=tool_environment(self.capsule), capture_output=True)
        if result.returncode != 0:
            raise RuntimeError('apply_patch reader failed')
        return [base64.b64decode(item['data']) if 'data' in item else item['errno']
                for item in json.loads(result.stdout)]

    def _scratch(self):
        self.count += 1
        scratch = self.scratch_root / str(self.count)
        scratch.mkdir(parents=True)
        if not self.scratch_profile.exists():
            self.scratch_profile.write_text(
                sandbox_profile(self.scratch_root, self.identity)
                + ''.join(f'(allow file-read* (literal {json.dumps(str(p))}))\n'
                          for p in (self.executable, self.entry)))
        return scratch

    def _verify(self, patch):
        """None if Codex's verification passes, else its message (without the common prefix)."""
        scratch = self._scratch()
        try:
            code, output, _, _ = self._run(self.scratch_profile, scratch, patch)
            if code != 0 and (message := _parse_message(output)) is not None:
                return message
            items = hunks(patch)
            if any(line.strip().startswith(ENVIRONMENT) for line in _patch_lines(patch)[:1]):
                return ('environment', 'apply_patch environment selection is unavailable for this turn')
            resolved = [os.path.join(self.capsule, path) for _, path, _, _ in items]
            contents = self._read([p for (kind, _, _, _), p in zip(items, resolved) if kind != 'add'])
            contents.reverse()
            seen = set()
            for index, ((kind, path, move, lines), target) in enumerate(zip(items, resolved)):
                if target in seen:
                    return f'invalid patch: multiple operations target {target}'
                seen.add(target)
                if kind == 'add':
                    continue
                content = contents.pop()
                context = 'Failed to read' if kind == 'delete' else 'Failed to read file to update'
                if isinstance(content, int):
                    return f'{context} {target}: {_io_error(content)}'
                if kind == 'delete':
                    try:
                        content.decode('utf-8')
                    except UnicodeDecodeError:
                        return f'{context} {target}: stream did not contain valid UTF-8'
                    continue
                failure = self._dry_update(scratch / str(index), content, lines, move)
                if failure is not None:
                    return failure.replace(str(scratch / str(index) / 'file'), target)
            return None
        finally:
            shutil.rmtree(scratch, ignore_errors=True)

    def _dry_update(self, root, content, lines, move):
        """Codex's own update of one file copy; None or the executable's error text."""
        root.mkdir()
        (root / 'file').write_bytes(content)
        header = f'*** Update File: {root / "file"}'
        body = lines[1:]
        if move is not None:
            body = [f'{MOVE}{root / "moved"}', *body[1:]]
        code, output, _, _ = self._run(self.scratch_profile, root, '\n'.join([BEGIN, header, *body, END]))
        return None if code == 0 else output.rstrip('\n')

    def apply(self, patch, *, structured=False):
        """One call: (model value, captured bytes, transcript record). The value is Codex's
        result text, or for code mode ('ok', {}) / ('error', text)."""
        failure = self._verify(patch)
        if failure is not None:
            text = failure[1] if isinstance(failure, tuple) else 'apply_patch verification failed: ' + failure
            return (('error', text) if structured else text), b'', {'verified': False}
        code, output, seconds, raw = self._run(self.profile, self.capsule, patch)
        text = format_exec_output(code, seconds, output)
        if structured:
            value = ('ok', {}) if code == 0 else ('error', text)
        else:
            value = text
        return value, raw, {'verified': True, 'exit_code': code}
