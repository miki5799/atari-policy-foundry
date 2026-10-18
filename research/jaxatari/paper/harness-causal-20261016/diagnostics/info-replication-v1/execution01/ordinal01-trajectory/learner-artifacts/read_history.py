import json
import sys
from pathlib import Path
from environment import request

panel = sys.argv[1]
result = json.loads(Path(panel + '.json').read_text())['result']
for i, episode in enumerate(result['episodes']):
    destination = Path(panel + '_history_' + str(i) + '.json')
    if destination.exists():
        continue
    rows = []
    start = 0
    while start is not None:
        page = request('history', history=episode['history'], start=start,
                       count=128, fields=['index', 'action', 'reward', 'next_observation',
                                          'initial_observation', 'terminated'])
        rows.extend(page['rows'])
        start = page['next_start']
    destination.write_text(json.dumps(rows, separators=(',', ':')))
    print(destination, len(rows))
