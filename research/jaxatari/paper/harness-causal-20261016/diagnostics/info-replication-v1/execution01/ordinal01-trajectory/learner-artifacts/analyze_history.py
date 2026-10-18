import json
import sys
from policy_validation_a import Policy

for path in sys.argv[1:]:
    rows = json.load(open(path))
    p = Policy()
    observation = rows[0]['initial_observation']
    last = None
    print('\nEPISODE', path)
    for row in rows[1:]:
        a = p.act(observation)
        obj = observation['objects']
        man = next((o for o in obj if o['category'] == 'Player'), None)
        pos = (man['x'], man['y']+man['height']) if man else None
        key = (p.mode, p.floor, p.goal, man is not None)
        if key != last or row['reward'] or row['index'] % 200 == 0:
            bombs = [(o['category'], o['x'], o['y']) for o in obj
                     if o['category'] in ('Bomb', 'MagicBomb')]
            print(row['index'], 'a', row['action'], 'p', pos, 'mode', key[:3],
                  'reward', row['reward'], 'bombs', bombs)
        last = key
        observation = row['next_observation']
