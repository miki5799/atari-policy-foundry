#!/usr/bin/env python3
"""Scientific run configurations: inspect/export locally; start via installed run route."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from jaxatari_harness.configuration import compile_run, split_recipe, restore_recipe


def read(path):
    return json.loads(Path(path).read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ('inspect', 'export', 'reserve', 'start'):
        command = commands.add_parser(name)
        command.add_argument('config', type=Path)
        if name == 'inspect':
            command.add_argument('--runtime', action='store_true', help='Include generated execution evidence')
        if name == 'export':
            command.add_argument('output', type=Path)
        if name in ('reserve', 'start'):
            command.add_argument('--run-id', required=True)
            command.add_argument('--learner', required=True)
            command.add_argument('--python', required=True)
    split = commands.add_parser('split', help='Write a separate lossless view; never edit the original run')
    split.add_argument('recipe', type=Path)
    split.add_argument('output', type=Path)
    restore = commands.add_parser('restore')
    restore.add_argument('directory', type=Path)
    execute = commands.add_parser('execute')
    execute.add_argument('directory', type=Path)
    args = parser.parse_args()
    if args.command == 'split':
        recipe_file = args.recipe / 'recipe.json' if args.recipe.is_dir() else args.recipe
        reservation_file = recipe_file.parent / 'reservation.json'
        parts = split_recipe(read(recipe_file),
            reservation=read(reservation_file) if reservation_file.is_file() else None)
        args.output.mkdir(parents=True, exist_ok=False)
        for name, value in parts.items():
            (args.output / (name + '.json')).write_text(json.dumps(value, indent=2) + '\n')
        return
    if args.command == 'restore':
        parts = {name: read(args.directory / (name + '.json')) for name in ('run', 'evaluation', 'runtime')}
        print(restore_recipe(parts).canonical_json)
        return
    if args.command == 'execute':
        from run_core import execute_directory
        execute_directory(args.directory)
        return
    recipe = compile_run(read(args.config))
    if args.command == 'inspect':
        print(json.dumps(split_recipe(recipe) if args.runtime else recipe.as_dict()['run'], indent=2))
        return
    if args.command == 'export':
        from jaxatari_harness.capsules import export
        print(json.dumps(export(recipe, args.output), indent=2))
        return
    from jaxatari_harness.preparation import reserve
    directory = reserve(recipe, args.run_id, executable=args.learner, python=args.python)
    print(directory, flush=True)
    if args.command == 'start':
        from run_core import execute_directory
        execute_directory(directory)


if __name__ == '__main__':
    main()
