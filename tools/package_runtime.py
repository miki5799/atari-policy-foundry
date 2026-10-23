#!/usr/bin/env python3
"""Build or verify an immutable, bounded runtime product; never select live routes."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from jaxatari_harness.runtime_package import build, verify


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    export = commands.add_parser('build')
    export.add_argument('--repository', type=Path, default=Path(__file__).resolve().parents[1])
    export.add_argument('--commit', required=True)
    export.add_argument('--profile', action='append', required=True)
    export.add_argument('--output', type=Path, required=True)
    check = commands.add_parser('verify')
    check.add_argument('package', type=Path)
    check.add_argument('--commit')
    check.add_argument('--manifest-sha256')
    args = parser.parse_args()
    if args.command == 'build':
        result = build(args.repository, args.commit, args.profile, args.output)
    else:
        value = verify(args.package, commit=args.commit, manifest_sha256=args.manifest_sha256)
        result = {'verified': True, 'source_commit': value['source_commit'],
                  'profiles': value['profiles'], 'files': len(value['files']),
                  'logical_bytes': sum(row['bytes'] for row in value['files'].values())}
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
