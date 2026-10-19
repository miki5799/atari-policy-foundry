#!/usr/bin/env python3
"""Review and explicitly finalize future neutral native contexts; no evaluation."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'research/jaxatari/scaffolds/common'))
from run_lifecycle import attestation_template, finalize_native_contexts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', type=Path, default=Path(__file__).resolve())
    commands = parser.add_subparsers(dest='command', required=True)
    inspect = commands.add_parser('inspect', help='Read-only external attestation template, never claims closure')
    inspect.add_argument('--run', type=Path, required=True)
    inspect.add_argument('--closure-export', type=Path, required=True)
    finalize = commands.add_parser('finalize', help='Explicit administrative archive after external writer-closure review')
    finalize.add_argument('--run', type=Path, required=True)
    finalize.add_argument('--closure-attestation', type=Path, required=True)
    finalize.add_argument('--attestation-sha256', required=True)
    finalize.add_argument('--compress', action='store_true')
    args = parser.parse_args()
    if args.command == 'inspect':
        result = attestation_template(args.run, args.closure_export, args.repository)
    else:
        result = finalize_native_contexts(args.run, args.closure_attestation, args.attestation_sha256, args.repository, args.compress)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
