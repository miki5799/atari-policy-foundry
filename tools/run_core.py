#!/usr/bin/env python3
"""Shared run entrypoint through an exact installed source.

Inspection is read-only. Starts require a clean installed source and an explicit
production or technical-qualification route. Scientific profiles stay unchanged.
"""
from pathlib import Path
import argparse
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from jaxatari_harness.recipes import PROFILE_IDS, resolve
from jaxatari_harness.preparation import reserve, load_reserved


PROFILE_ALIASES = {
    'kingkong-fixed0-free':'study-experiment-free-kingkong-fixed0-v1',
    'kingkong-fixed0-rollout':'study-experiment-rollout-kingkong-fixed0-v1',
    'pong':'v42-pong-deterministic-v1',
    'pong-instruments':'v412-pong-deterministic-v1',
    'pong-discovery':'v413-pong-deterministic-v1',
    'pong-hypotheses':'v414-pong-deterministic-v1',
    'donkeykong':'a32-donkeykong-deterministic-v1',
    'donkeykong-free':'study-experiment-free-donkeykong-deterministic-v1',
    'donkeykong-rollout':'study-experiment-rollout-donkeykong-deterministic-v1',
    'kangaroo':'a32-kangaroo-deterministic-v1',
    'kangaroo-free':'study-experiment-free-kangaroo-deterministic-v1',
    'kangaroo-rollout':'study-experiment-rollout-kangaroo-deterministic-v1',
    'autonomous-blind':'paper-autonomous-blind-kingkong-v1',
    'autonomous-scalar':'paper-autonomous-scalar-kingkong-v1',
    'autonomous-trajectory':'paper-autonomous-trajectory-kingkong-v1',
    'search-independent':'current-search-independent-kingkong-v1',
    'search-revision':'current-search-revision-kingkong-v1',
}
PROFILE_ALIASES = {alias: profile for alias, profile in PROFILE_ALIASES.items() if profile in PROFILE_IDS}

def main():
    if sys.argv[1:] == ['--profiles']:
        print(json.dumps(PROFILE_ALIASES, indent=2))
        return

    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    for command in ('inspect','reserve','start'):
        p=sub.add_parser(command);p.add_argument('profile',choices=sorted(PROFILE_IDS | PROFILE_ALIASES.keys()))
        p.add_argument('--model',required=True);p.add_argument('--reasoning-effort',required=True)
        if command in ('reserve','start'):
            p.add_argument('--run-id',required=True);p.add_argument('--learner','--codex',dest='learner',required=True);p.add_argument('--python',required=True);p.add_argument('--auth-file',type=Path)
            p.add_argument('--pi-sandbox-executable',type=Path);p.add_argument('--pi-sdk-root',type=Path);p.add_argument('--pi-auth-source',type=Path);p.add_argument('--learner-auth-home',type=Path)
    p=sub.add_parser('execute');p.add_argument('directory',type=Path)
    args=parser.parse_args()
    if args.command in ('inspect','reserve','start'):
        recipe=resolve(PROFILE_ALIASES.get(args.profile,args.profile),model=args.model,reasoning_effort=args.reasoning_effort)
        if args.command=='inspect':print(recipe.canonical_json);return
        directory=reserve(recipe,args.run_id,executable=args.learner,python=args.python,auth_file=args.auth_file,pi_sandbox_executable=args.pi_sandbox_executable,pi_sdk_root=args.pi_sdk_root,pi_auth_source=args.pi_auth_source,learner_auth_home=args.learner_auth_home)
        print(directory, flush=True)
        if args.command == 'reserve': return
        args.directory = directory
    return execute_directory(args.directory)


def execute_directory(directory):
    recipe,reservation=load_reserved(directory)
    from jaxatari_harness.backends.factory import build_backend
    from jaxatari_harness.autonomous import AutonomousRun
    from jaxatari_harness.evaluation import SubprocessFinalEvaluator
    from jaxatari_harness.terminal import execute_registered, TerminalReportingError
    from jaxatari_harness.installation import install_root, local_root
    profile = recipe.as_dict()['profile']
    if profile['controller'] == 'controlled-search':
        from jaxatari_harness.controllers.search import SearchRun
        from jaxatari_harness.controllers.search_generation import FreshCodexGenerator
        from jaxatari_harness.identity import snapshot
        def identity_provider():
            return {**snapshot(), 'source_commit': reservation['source_commit']}
        run = SearchRun(directory, FreshCodexGenerator(profile, reservation['generation_config']),
            SubprocessFinalEvaluator(reservation['python']), reservation=reservation,
            identity_provider=identity_provider)
    else:
        backend=build_backend(recipe,reservation,
            [Path(__file__).resolve(),install_root()/'PROJECT_STATE.md',local_root()/'upstream/pyproject.toml'])
        run=AutonomousRun(directory,backend,SubprocessFinalEvaluator(reservation['python']),
            reservation['evaluation_seeds'],reservation=reservation)
    try:
        execute_registered(recipe,run,reservation)
    except TerminalReportingError as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1) from error

if __name__=='__main__':main()
