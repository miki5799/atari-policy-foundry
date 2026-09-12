"""Read current coordinator records. Never sends learner input or runs games."""
import datetime
import json
from pathlib import Path

BASE = Path('/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/worktrees')
HERE = Path(__file__).parent


def read(path):
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        return None
    except (OSError, json.JSONDecodeError) as error:
        return {'read_error': str(error)}


def snapshot():
    contract = read(HERE / 'contract.json')
    arms = []
    for arm in contract['arms']:
        worktree = BASE / arm['branch']
        run = Path(arm['run_directory']) if arm.get('run_directory') else worktree / '.local/jaxatari/runs' / arm['run_id']
        status = read(run / 'private/status.json')
        result = read(run / 'private/result.json')
        item = {**arm, 'worktree': str(worktree), 'run_directory': str(run),
                'status': status or {'state': 'no-supervisor-status'},
                'launch': read(Path(arm['launch_record']) if arm.get('launch_record') else
                               worktree / 'research/jaxatari/runs' / arm['run_id'] / 'launch.json')}
        if result:
            item['result_summary'] = {k: v for k, v in result.items() if k != 'episodes'}
            item['episode_count'] = len(result.get('episodes', []))
        arms.append(item)
    return {'observed_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'read_only': True, 'arms': arms}


if __name__ == '__main__':
    print(json.dumps(snapshot(), indent=2))
