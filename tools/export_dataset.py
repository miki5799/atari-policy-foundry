"""Export the run store's records and readable transcripts for the public dataset.

For each run under .runs/<game>/<run>/ this writes to OUT/runs/<game>/<run>/:
  record.tar.gz     text files of the run (contract, status, candidates, frozen
                    policy, results, learner workspace), at most 10 MB each
  policy.py         the frozen policy, if any, for browsing
  result.json       the evaluation result, if any, for browsing
  transcript.jsonl.gz  the radix transcript with payloads decoded and opaque
                    provider blobs (encrypted reasoning, signatures) removed
Paths under the home directory are rewritten (scrub()): paths in this
checkout or its worktrees become repo-relative, other home paths start with ~.
The files are uploaded with `hf upload` to the run dataset. Usage:
  python tools/export_dataset.py .runs OUT_DIR [--jobs N]
"""
import argparse
import base64
import gzip
import io
import json
import os
import re
import sys
import tarfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HOME = re.escape(str(Path.home())).encode()
REPO = re.escape(Path(__file__).resolve().parents[1].name).encode()
RULES = [
    (re.compile(HOME + rb'/(?:[^"\s]*/)?' + REPO + rb'/'), b''),
    (re.compile(HOME + rb'/(?:[^"\s]*/)?' + REPO + rb'(?![\w/])'), b'.'),
    (re.compile(HOME + rb'(?![\w])'), b'~'),
    (re.compile(rb'/Users/[\w.-]+'), b'~'),
    (re.compile(rb'\b' + re.escape(Path.home().name).encode() + rb'\b'), b'user'),
    # Credentials that reached a learner's environment (Codex shell snapshots, auth).
    (re.compile(rb'(?<![\w-])(?:sk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,}|hf_[A-Za-z0-9]{30,}|gh[pousr]_[A-Za-z0-9]{30,}'
                rb'|github_pat_[A-Za-z0-9_]{30,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{35}'
                rb'|eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]+)'), b'<redacted>'),
]
SECRET_FILES = {'auth.json', '.env', '.netrc', 'credentials', 'credentials.json'}
# Codex's own state in a learner's CODEX_HOME: only its session logs are exported.
CODEX_HOME_KEEP = {'sessions'}
TEXT = ('.py', '.md', '.json', '.jsonl', '.txt', '.csv', '.toml', '.yaml', '.yml', '.sh', '.patch', '.diff', '.log')
SKIP_DIRS = {'.python-bin', 'mailbox', 'telemetry-v2', '__pycache__', '.git', '.retention', 'node_modules', '.venv'}
MAX_FILE = 10_000_000
OPAQUE_KEYS = {'encrypted_content', 'signature', 'thought_signature', 'thoughtSignature', 'x-codex-turn-state'}
OPAQUE = re.compile(r'^[A-Za-z0-9+/=_-]{1000,}$')


def scrub(data: bytes) -> bytes:
    for pattern, replacement in RULES:
        data = pattern.sub(replacement, data)
    return data


def strip_opaque(value):
    if isinstance(value, dict):
        return {k: ('<removed>' if k in OPAQUE_KEYS else strip_opaque(v)) for k, v in value.items()}
    if isinstance(value, list):
        return [strip_opaque(v) for v in value]
    if isinstance(value, str) and OPAQUE.match(value):
        return f'<opaque {len(value)} chars removed>'
    return value


def decode_payload(raw: str):
    text = base64.b64decode(raw).decode('utf-8', 'replace')
    try:
        return json.loads(text)
    except ValueError:
        pass
    events = []
    for line in text.splitlines():
        line = line.strip()
        if line.startswith('data:'):
            line = line[5:].strip()
        if not line or line == '[DONE]' or line.startswith(('event:', 'id:', ':')):
            continue
        try:
            events.append(json.loads(line))
        except ValueError:
            events.append(line)
    final = [e for e in events if isinstance(e, dict) and e.get('type') in ('response.completed', 'response.done', 'response.incomplete')]
    if final:
        return final
    # Drop streaming deltas when the stream also carries completed items.
    if any(isinstance(e, dict) and str(e.get('type', '')).endswith('.done') for e in events):
        events = [e for e in events if not (isinstance(e, dict) and str(e.get('type', '')).endswith('.delta'))]
    return events if events else text


def convert_transcript(path: Path) -> bytes:
    out = io.BytesIO()
    with gzip.open(path, 'rt', encoding='utf-8', errors='replace') as stream, \
            gzip.GzipFile(fileobj=out, mode='wb', mtime=0) as target:
        for line in stream:
            try:
                record = json.loads(line)
            except ValueError:
                continue
            for key in [k for k in record if k.endswith('_b64')]:
                value = record.pop(key)
                if value:
                    record[key[:-4]] = decode_payload(value)
            record = strip_opaque(record)
            target.write(scrub(json.dumps(record, ensure_ascii=False).encode()) + b'\n')
    return out.getvalue()


def export_run(args):
    run, out = Path(args[0]), Path(args[1])
    game, name = run.parent.name, run.name
    target = out / 'runs' / game / name
    target.mkdir(parents=True, exist_ok=True)
    omitted = []
    buffer = io.BytesIO()
    with gzip.GzipFile(fileobj=buffer, mode='wb', mtime=0) as gz, tarfile.open(fileobj=gz, mode='w') as tar:
        for root, dirs, files in os.walk(run):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            if os.path.basename(root) == 'codex-home':
                dirs[:] = [d for d in dirs if d in CODEX_HOME_KEEP]
                files = []
            for f in sorted(files):
                p = Path(root) / f
                if p.is_symlink() or f.endswith(('.manifest.json', '.lock')) or 'transcript' in f or f in SECRET_FILES:
                    continue
                if not f.endswith(TEXT):
                    continue
                if p.stat().st_size > MAX_FILE:
                    omitted.append(str(p.relative_to(run)))
                    continue
                data = scrub(p.read_bytes())
                info = tarfile.TarInfo(f'{name}/{p.relative_to(run)}')
                info.size, info.mtime, info.mode = len(data), 0, 0o644
                tar.addfile(info, io.BytesIO(data))
                rel = str(p.relative_to(run))
                if rel == 'private/frozen/policy.py':
                    (target / 'policy.py').write_bytes(data)
                if rel == 'private/result.json':
                    (target / 'result.json').write_bytes(data)
        if omitted:
            data = ('Files over 10 MB left out of this archive:\n' + '\n'.join(omitted) + '\n').encode()
            info = tarfile.TarInfo(f'{name}/OMITTED.txt')
            info.size, info.mtime, info.mode = len(data), 0, 0o644
            tar.addfile(info, io.BytesIO(data))
    (target / 'record.tar.gz').write_bytes(buffer.getvalue())
    transcript = run / 'private' / 'radix-transcript.jsonl.gz'
    if transcript.exists():
        (target / 'transcript.jsonl.gz').write_bytes(convert_transcript(transcript))
    return f'{game}/{name}'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('runs')
    parser.add_argument('out')
    parser.add_argument('--jobs', type=int, default=6)
    parser.add_argument('--only', default=None, help='glob of game/run to export')
    a = parser.parse_args()
    runs = sorted(p for p in Path(a.runs).glob(a.only or '*/*') if p.is_dir() and not p.parent.name.startswith('_'))
    with ProcessPoolExecutor(a.jobs) as pool:
        for i, done in enumerate(pool.map(export_run, [(str(r), a.out) for r in runs]), 1):
            if i % 100 == 0:
                print(i, done, file=sys.stderr)
    print(len(runs), 'runs exported', file=sys.stderr)


if __name__ == '__main__':
    main()
