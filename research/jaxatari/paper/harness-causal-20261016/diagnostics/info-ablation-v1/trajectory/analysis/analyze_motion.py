import collections
import json
import sys

for path in sys.argv[1:]:
    rows = json.load(open(path))
    print('\nHISTORY', path)
    floor_counts = collections.Counter()
    last_floor = None
    for r in rows[1:]:
        obs = r['observation']['objects']
        nxt = r['next_observation']['objects']
        p = next((o for o in obs if o['category'] == 'Player'), None)
        q = next((o for o in nxt if o['category'] == 'Player'), None)
        if not p or not q:
            continue
        foot = q['y'] + q['height']
        floor_counts[foot] += 1
        if foot in (228,204,180,156,132,108,84,60,40):
            if last_floor != foot:
                print('Landing', r['index'], q['x'], foot)
                last_floor = foot
        if r['action'] == 1:
            i = r['index']
            end = rows[min(len(rows)-1, i+13)]
            ep = next((o for o in end['next_observation']['objects'] if o['category'] == 'Player'), None)
            print('Jump', i, 'from', (p['x'], p['y']), 'prev_a', rows[i-1].get('action'), 'first_dx', q['x']-p['x'], 'end', ep and (ep['x'],ep['y']))
        if q['y'] - p['y'] == 2 and q['x'] == p['x'] and q['y'] % 24 == 22:
            print('Potential death', r['index'], 'at', (p['x'],p['y']), 'a', r['action'], 'bombs', [(o['category'],o['x'],o['y']) for o in obs if o['category'] in ('Bomb','MagicBomb')])
    print('Most visited feet',floor_counts.most_common(12))
