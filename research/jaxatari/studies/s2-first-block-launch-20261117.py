"""Run only S2 block 1 through the original, pinned study scheduler."""
import importlib.util
import os
from pathlib import Path
import sys


ROOT = Path.home() / 'dev/atari_policy_foundry_mirror'
STATE = ROOT / '.runs/_studies/interactive-access-20261116'
SCHEDULE = STATE / 'schedule/scheduler.py'
BLOCK_ID = 's2-b1'


def load_scheduler():
    os.environ['JAXATARI_STUDY_ROOT'] = str(ROOT)
    spec = importlib.util.spec_from_file_location('original_study_scheduler', SCHEDULE)
    original = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(original)

    class FirstBlockQueue(original.Queue):
        def __init__(self, plan, package):
            super().__init__(plan, package)
            blocks = [block for block in plan['blocks'] if block['id'] == BLOCK_ID]
            if len(blocks) != 1 or set(blocks[0]['cells']) != {
                    'seaquest-scalar', 'seaquest-tests', 'mspacman-scalar', 'mspacman-tests'}:
                raise ValueError('Original first block does not match the authorized cells.')
            if 's1-b1' not in self.state.get('completed_blocks', []):
                raise ValueError('S1 block 1 must close before S2 block 1 starts.')
            if self.state.get('complete'):
                raise ValueError('The full study already reports completion.')
            self.plan = {**plan, 'blocks': blocks}

        def save(self):
            if self.state.pop('complete', False):
                completed = self.state.setdefault('completed_blocks', [])
                if BLOCK_ID not in completed:
                    completed.append(BLOCK_ID)
            super().save()

    original.Queue = FirstBlockQueue
    return original


if __name__ == '__main__':
    scheduler = load_scheduler()
    if sys.argv[1:] == ['--verify']:
        queue = scheduler.Queue(scheduler.read(scheduler.CONFIG / 'plan.json'), None)
        print(queue.plan['blocks'], queue.state['pause'])
    elif not sys.argv[1:]:
        scheduler.main()
    else:
        raise SystemExit('Usage: s2-first-block-launch-20261117.py [--verify]')
