import json
import sys
from pathlib import Path
from environment import request

panel = Path(sys.argv[1])
result = json.loads(panel.read_text())['result']
for i, episode in enumerate(result['episodes']):
    path = panel.with_name(panel.stem + '_history_' + str(i) + '.json')
    if not path.exists():
        rows = []
        start = 0
        while True:
            page = request('history', history=episode['history'], start=start, count=128)
            rows.extend(page['rows'])
            if page['next_start'] is None:
                break
            start = page['next_start']
        path.write_text(json.dumps(rows, separators=(',', ':')))
    else:
        rows = json.loads(path.read_text())
    print('EPISODE', i, episode)
    last = None
    for row in rows:
        ob = row.get('next_observation', row.get('initial_observation', {}))
        objs = ob.get('objects', [])
        p = next((o for o in objs if o['category'] == 'Player'), None)
        hud = {o['category']: o['value'] for o in objs if o['hud']}
        dynamic = [(o['category'], o['x'], o['y'], o['width'], o['height']) for o in objs if o['category'] in ('Bomb', 'MagicBomb')]
        signature = (p and (p['x'], p['y']), hud.get('Lives'))
        if signature != last or row.get('reward'):
            print(row['index'], 'a', row.get('action'), 'r', row.get('reward'), 'p', signature, 'hud', hud, 'bombs', dynamic)
        last = signature
