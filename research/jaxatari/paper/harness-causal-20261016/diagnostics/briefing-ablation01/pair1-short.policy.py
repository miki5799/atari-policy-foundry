import heapq
import math


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.t = -1
        self.last = None
        self.route = None
        self.layout = None
        self.offsets = {}
        self.bad = {}
        self.bombs = []
        self.speed = 4.0
        self.climb_speed = 3.0
        self.jump = None
        self.jump_height = 14.0
        self.jump_length = 7.5
        self.fire_drift = 0.0
        self.fire_step = -100
        self.face = 1
        self.still = 0
        self.move_stall = 0
        self.missing = 0
        self.ever_seen = False
        self.lives = None
        self.probed = False

    def _commit(self, action, p):
        action = int(action)
        if action not in (0, 1, 2, 3, 4, 5):
            action = 0
        p['action'] = action
        p['step'] = self.t
        self.last = p
        if action == 1:
            self.fire_step = self.t
            if p['ground']:
                self.probed = True
        if action == 3:
            self.face = 1
        elif action == 4:
            self.face = -1
        return action

    def _track(self, objects, dt):
        current = []
        for o in objects:
            if o['category'] in ('Bomb', 'MagicBomb'):
                current.append({'x': o['x'] + o['width'] * 0.5,
                                'y': o['y'] + o['height'] * 0.5,
                                'w': max(1, o['width']), 'h': max(1, o['height']),
                                'cat': o['category'], 'vx': 0.0, 'vy': 0.0,
                                'age': 1})
        pairs = []
        for i, b in enumerate(current):
            for j, old in enumerate(self.bombs):
                if b['cat'] != old['cat']:
                    continue
                ex = b['x'] - old['x'] - old['vx'] * dt
                ey = b['y'] - old['y'] - old['vy'] * dt
                if abs(ex) < 42 and abs(ey) < 48:
                    pairs.append((ex * ex + ey * ey, i, j))
        used_new = set()
        used_old = set()
        for _, i, j in sorted(pairs):
            if i in used_new or j in used_old:
                continue
            used_new.add(i)
            used_old.add(j)
            b, old = current[i], self.bombs[j]
            vx = (b['x'] - old['x']) / dt
            vy = (b['y'] - old['y']) / dt
            if old['age'] > 1:
                if vx * old['vx'] >= 0:
                    vx = 0.75 * vx + 0.25 * old['vx']
                if vy * old['vy'] >= 0:
                    vy = 0.75 * vy + 0.25 * old['vy']
            b['vx'] = max(-24.0, min(24.0, vx))
            b['vy'] = max(-24.0, min(24.0, vy))
            b['age'] = old['age'] + 1
        self.bombs = current

    def _world(self, objects, p):
        floors = []
        ladders = []
        raw = sorted((o for o in objects if o['category'] == 'Platform'
                      and o['width'] > 2 and o['height'] > 0),
                     key=lambda o: (o['y'], o['x']))
        for o in raw:
            a, b, y, h = o['x'], o['x'] + o['width'], o['y'], o['height']
            merged = False
            for f in floors:
                if abs(f['y'] - y) <= 2 and a <= f['b'] + max(3, p['w'] * 0.5) and b >= f['a'] - 3:
                    f['a'] = min(f['a'], a)
                    f['b'] = max(f['b'], b)
                    f['y'] = min(f['y'], y)
                    f['h'] = max(f['h'], h)
                    merged = True
                    break
            if not merged:
                floors.append({'a': a, 'b': b, 'y': y, 'h': h})
        for o in objects:
            if o['category'] == 'Ladder' and o['height'] > 2 and o['width'] > 0:
                ladders.append({'x': o['x'] + o['width'] * 0.5,
                                'y1': o['y'], 'y2': o['y'] + o['height'],
                                'w': o['width'],
                                'key': (o['x'], o['y'], o['width'], o['height'])})
        ladders.sort(key=lambda l: (l['y1'], l['x']))
        if not floors:
            heights = []
            for l in ladders:
                heights.extend((l['y1'], l['y2']))
            if not heights:
                heights = [p['foot']]
            for y in sorted(heights):
                if not floors or abs(y - floors[-1]['y']) > 6:
                    floors.append({'a': 0, 'b': 160, 'y': y, 'h': 2})
        floors.sort(key=lambda f: (f['y'], f['a']))
        for f in floors:
            f['key'] = (f['a'], f['b'], f['y'], f['h'])
            f['stand'] = f['y'] + self.offsets.get(f['key'], min(2.0, f['h'] * 0.25))
        signature = (tuple(f['key'] for f in floors), tuple(l['key'] for l in ladders))
        return floors, ladders, signature

    def _nearest(self, floors, x, foot):
        best, score = 0, float('inf')
        for i, f in enumerate(floors):
            gap = max(f['a'] - x, x - f['b'], 0.0)
            s = abs(foot - f['stand']) + gap * 2.0
            if s < score:
                best, score = i, s
        return best, score

    def _climb_route(self, ladder, start, end, phase='walk'):
        return {'kind': 'climb', 'phase': phase, 'x': ladder['x'],
                'w': ladder['w'], 'key': ladder['key'], 'from': start,
                'to': end, 'dir': 2 if end < start else 5,
                'started': False, 'stall': 0, 'tries': 0, 'age': 0}

    def _greedy(self, p, floors, ladders, goal_y):
        if goal_y >= p['foot'] - 12:
            return None
        base = self.jump['base'] if self.jump else p['foot']
        choices = []
        for l in ladders:
            middle = (l['y1'] + l['y2']) * 0.5
            bottom_gap = abs(base - l['y2'])
            inside = (l['y1'] - 3 <= p['foot'] <= l['y2'] + 8 and
                      abs(p['cx'] - l['x']) <= max(7, (p['w'] + l['w']) * 0.5))
            if l['y1'] >= base - 10:
                continue
            if bottom_gap > 21 and not (inside and self.jump is None):
                continue
            top = l['y1']
            bottom = l['y2']
            for f in floors:
                if f['a'] - 7 <= l['x'] <= f['b'] + 7:
                    if abs(f['stand'] - l['y1']) < abs(top - l['y1']) + 13:
                        if abs(f['stand'] - l['y1']) <= 13:
                            top = f['stand']
                    if abs(f['stand'] - l['y2']) <= 13:
                        bottom = f['stand']
            if top >= bottom - 7:
                continue
            cost = abs(p['cx'] - l['x']) / max(1.0, self.speed)
            cost += bottom_gap * 0.6 + max(0, top - goal_y) * 0.12
            if self.bad.get(l['key'], -1) > self.t:
                cost += 50
            choices.append((cost, l, bottom, top, inside, middle))
        if not choices:
            return None
        _, l, bottom, top, inside, middle = min(choices, key=lambda q: q[0])
        phase = 'climb' if inside and p['foot'] < bottom - 8 and self.jump is None else 'walk'
        r = self._climb_route(l, bottom, top, phase)
        if phase == 'climb':
            r['started'] = True
        return r

    def _walk_cost(self, x1, x2, f, ph):
        cost = abs(x2 - x1) / max(1.0, self.speed)
        lo, hi = min(x1, x2) - 5, max(x1, x2) + 5
        for b in self.bombs:
            if lo < b['x'] < hi and abs(b['y'] - (f['stand'] - ph * 0.4)) < ph * 0.75 + 6:
                cost += 3.0 if b['cat'] == 'Bomb' else 4.0
        return cost

    def _plan(self, p, floors, ladders, princess):
        goal_x = princess['x'] + princess['width'] * 0.5 if princess else 80.0
        goal_y = princess['y'] + princess['height'] if princess else min(f['stand'] for f in floors)
        base = self.jump['base'] if self.jump else p['foot']
        support, support_dist = self._nearest(floors, p['cx'], base)
        if support_dist > 11 and self.jump is None:
            recovery = self._greedy(p, floors, ladders, goal_y)
            if recovery and recovery['phase'] == 'climb':
                return recovery
        nodes = []
        adjacency = []
        by_floor = [[] for _ in floors]

        def add_node(fi, x):
            index = len(nodes)
            nodes.append((fi, x))
            adjacency.append([])
            by_floor[fi].append(index)
            return index

        start = add_node(support, p['cx'])
        goals = []
        for i, f in enumerate(floors):
            margin = min(p['w'] * 0.35, (f['b'] - f['a']) * 0.25)
            x = max(f['a'] + margin, min(f['b'] - margin, goal_x))
            goals.append(add_node(i, x))
        vertical = []
        for l in ladders:
            eligible = []
            for i, f in enumerate(floors):
                if (f['a'] - l['w'] * 0.5 - 3 <= l['x'] <= f['b'] + l['w'] * 0.5 + 3
                        and l['y1'] - 13 <= f['stand'] <= l['y2'] + 13):
                    eligible.append(i)
            eligible.sort(key=lambda i: floors[i]['stand'])
            clean = []
            for i in eligible:
                if not clean or floors[i]['stand'] - floors[clean[-1]]['stand'] > 5:
                    clean.append(i)
            for top, bottom in zip(clean, clean[1:]):
                if floors[bottom]['stand'] - floors[top]['stand'] < 9:
                    continue
                a = add_node(top, l['x'])
                b = add_node(bottom, l['x'])
                vertical.append((a, b, l))
        for fi, indices in enumerate(by_floor):
            for k, a in enumerate(indices):
                for b in indices[k + 1:]:
                    cost = self._walk_cost(nodes[a][1], nodes[b][1], floors[fi], p['h'])
                    adjacency[a].append((b, cost, None))
                    adjacency[b].append((a, cost, None))
        for a, b, l in vertical:
            ya = floors[nodes[a][0]]['stand']
            yb = floors[nodes[b][0]]['stand']
            cost = abs(yb - ya) / max(1.0, self.climb_speed) + 1.2
            if self.bad.get(l['key'], -1) > self.t:
                cost += 50.0
            for bomb in self.bombs:
                if abs(bomb['x'] - l['x']) < 12 and ya - 10 < bomb['y'] < yb + 5:
                    cost += 4.0
            adjacency[a].append((b, cost, l))
            adjacency[b].append((a, cost, l))
        distances = [float('inf')] * len(nodes)
        previous = [None] * len(nodes)
        distances[start] = 0.0
        queue = [(0.0, start)]
        while queue:
            distance, a = heapq.heappop(queue)
            if distance != distances[a]:
                continue
            for b, cost, ladder in adjacency[a]:
                new = distance + cost
                if new + 1e-8 < distances[b]:
                    distances[b] = new
                    previous[b] = (a, ladder)
                    heapq.heappush(queue, (new, b))
        reachable = [i for i in goals if distances[i] < float('inf')]
        if not reachable:
            return self._greedy(p, floors, ladders, goal_y)

        def goal_cost(i):
            fi, x = nodes[i]
            y = floors[fi]['stand']
            penalty = 8.0 * abs(y - goal_y) + 1.5 * abs(x - goal_x)
            if princess and y < princess['y'] + princess['height'] * 0.5:
                penalty += 180
            return penalty + distances[i] * 0.8

        target = min(reachable, key=goal_cost)
        path = []
        cursor = target
        while previous[cursor] is not None:
            a, ladder = previous[cursor]
            path.append((a, cursor, ladder))
            cursor = a
        path.reverse()
        for a, b, ladder in path:
            if ladder is not None:
                return self._climb_route(ladder, floors[nodes[a][0]]['stand'],
                                         floors[nodes[b][0]]['stand'])
        fi, x = nodes[target]
        if floors[fi]['stand'] > goal_y + 20:
            fallback = self._greedy(p, floors, ladders, goal_y)
            if fallback:
                return fallback
        return {'kind': 'goal', 'x': x, 'floor': floors[fi]['stand'], 'wait': 0, 'age': 0}

    def _navigate(self, p, floors, ladders, princess):
        for _ in range(4):
            if self.route is None:
                self.route = self._plan(p, floors, ladders, princess)
            r = self.route
            if r is None:
                return 2
            r['age'] += 1
            base = self.jump['base'] if self.jump else p['foot']
            if r['kind'] == 'goal':
                if abs(base - r['floor']) > 24:
                    self.route = None
                    continue
                diff = r['x'] - p['cx']
                if abs(diff) > max(3.0, self.speed * 0.55):
                    return 3 if diff > 0 else 4
                r['wait'] += 1
                if r['wait'] % 9 == 4 and self.t - self.fire_step > 3:
                    return 1
                return 2
            if r['age'] > 300:
                self.bad[r['key']] = self.t + 90
                self.route = None
                continue
            direction = -1 if r['dir'] == 2 else 1
            remaining = (r['to'] - p['foot']) * direction
            if remaining <= 3 and (r['started'] or abs(p['foot'] - r['from']) > 8):
                self.route = None
                continue
            tolerance = max(2.4, min((r['w'] + p['w']) * 0.45, self.speed * 0.6 + 1.0))
            offsets = (0.0, -3.0, 3.0, -6.0, 6.0, 0.0)
            aim = r['x'] + offsets[min(r['tries'], len(offsets) - 1)]
            if r['phase'] == 'walk':
                if abs(base - r['from']) > 25:
                    self.route = None
                    continue
                diff = aim - p['cx']
                tol = tolerance if r['tries'] == 0 else max(2.0, self.speed * 0.51)
                if abs(diff) > tol:
                    if not (r['age'] % 6 == 0 and abs(diff) < self.speed * 0.8 + 1):
                        return 3 if diff > 0 else 4
                r['phase'] = 'climb'
                r['stall'] = 0
            previous_action = self.last['action'] if self.last else 0
            if previous_action == r['dir']:
                if p['dy'] * direction > 0.25:
                    r['started'] = True
                    r['stall'] = 0
                else:
                    r['stall'] += 1
            if r['started'] and r['stall'] >= 2 and remaining < 13:
                self.route = None
                continue
            if r['stall'] >= 2 and abs(p['cx'] - aim) > tolerance:
                return 3 if aim > p['cx'] else 4
            if not r['started'] and r['stall'] >= 3:
                r['tries'] += 1
                r['stall'] = 0
                r['phase'] = 'walk'
                if r['tries'] >= 6:
                    self.bad[r['key']] = self.t + 100
                    self.route = None
                    if p['ground'] and self.t - self.fire_step > 4:
                        return 1
                continue
            if r['started'] and r['stall'] >= 6:
                if remaining > 19:
                    self.bad[r['key']] = self.t + 80
                self.route = None
                continue
            return r['dir']
        return 0

    def _curve(self, age):
        u = age / max(3.0, self.jump_length)
        if u <= 0 or u >= 1:
            return 0.0
        return -4.0 * self.jump_height * u * (1.0 - u)

    def _avoid(self, nav, p, floors):
        nearby = [b for b in self.bombs
                  if abs(b['x'] - p['cx']) < 75 + abs(b['vx']) * 5
                  and p['y'] - 65 < b['y'] < p['foot'] + 65]
        if not nearby:
            return nav
        r = self.route
        ladder = (r is not None and r['kind'] == 'climb' and r['phase'] == 'climb'
                  and abs(p['cx'] - r['x']) < max(8, r['w'] + p['w'] * 0.5)
                  and self.jump is None)
        climbing = ladder and r['started']
        follow_x = self.speed if nav == 3 else -self.speed if nav == 4 else 0.0
        follow_y = -self.climb_speed if nav == 2 else self.climb_speed if nav == 5 else 0.0
        landing = 250.0
        for f in floors:
            if f['a'] - 2 <= p['cx'] <= f['b'] + 2 and f['stand'] >= p['foot'] - 3:
                landing = min(landing, f['stand'])
        times = (0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0)

        def risk(action):
            total, peak, early = 0.0, 0.0, 0.0
            for t in times:
                ax = self.speed if action == 3 else -self.speed if action == 4 else 0.0
                if action == 1:
                    x = p['cx'] + self.fire_drift * self.face * min(t, 1.0) + follow_x * max(0.0, t - 1.0)
                else:
                    x = p['cx'] + ax * min(t, 2.0) + follow_x * max(0.0, t - 2.0)
                x = max(p['w'] * 0.5, min(160 - p['w'] * 0.5, x))
                if self.jump:
                    age = self.jump['age']
                    foot = min(self.jump['base'], p['foot'] + self._curve(age + t) - self._curve(age))
                elif action == 1 and p['ground']:
                    foot = p['foot'] + self._curve(t)
                elif ladder:
                    ay = -self.climb_speed if action == 2 else self.climb_speed if action == 5 else 0.0
                    commitment = 3.0 if action in (2, 5) and action != nav else 2.0
                    foot = p['foot'] + ay * min(t, commitment) + follow_y * max(0.0, t - commitment)
                    foot = max(min(r['from'], r['to']), min(max(r['from'], r['to']), foot))
                elif not p['ground']:
                    foot = min(landing, p['foot'] + p['dy'] * t + 0.65 * t * t)
                else:
                    foot = p['foot']
                instant = 0.0
                for b in nearby:
                    bx = b['x'] + b['vx'] * t
                    by = b['y'] + b['vy'] * t
                    if bx < 0 or bx > 160 or by < -10 or by > 265:
                        continue
                    horizontal = abs(x - bx) - (p['w'] * 0.41 + b['w'] * 0.46)
                    vertical = max(foot - p['h'] + 2 - (by + b['h'] * 0.46),
                                   by - b['h'] * 0.46 - (foot - 1))
                    value = 0.0
                    if horizontal < 0 and vertical < 0:
                        value = 65.0 + min(20.0, -horizontal - vertical)
                    elif horizontal < 3 and vertical < 2:
                        value = max(0.0, 3 - horizontal) * max(0.0, 2 - vertical) * 0.3
                    value /= 0.8 + 0.38 * t
                    instant += value
                total += instant
                peak = max(peak, instant)
                if t <= 4.0:
                    early = max(early, instant)
            return peak * 1.35 + total * 0.28, early

        base_risk, early = risk(nav)
        if early < 9.0:
            return nav
        candidates = [nav, 0]
        if p['ground'] and self.jump is None and self.t - self.fire_step >= 3 and not climbing:
            candidates.append(1)
        if climbing:
            candidates.extend((2, 5))
        else:
            candidates.extend((3, 4))
        best_action, best_score = nav, base_risk
        for action in dict.fromkeys(candidates):
            value, _ = risk(action)
            if action != nav:
                if action == 1:
                    value += 2.8
                elif action == 0:
                    value += 2.0
                elif action in (3, 4):
                    value += 5.0 if nav in (3, 4) else 7.0
                else:
                    value += 6.0
            if action in (3, 4) and p['ground'] and not ladder:
                f = floors[p['floor']]
                test_x = p['cx'] + (self.speed if action == 3 else -self.speed) * 2
                if (f['a'] > 1 and test_x < f['a'] + p['w'] * 0.2) or (f['b'] < 159 and test_x > f['b'] - p['w'] * 0.2):
                    value += 55.0
            if value + 0.05 < best_score:
                best_score, best_action = value, action
        return best_action

    def act(self, observation):
        step = observation['episode_step']
        if step < self.t or (step == 0 and self.t >= 0):
            self.reset()
        dt = max(1, min(8, step - self.t))
        self.t = step
        objects = observation['objects']
        players = []
        princess = None
        lost = False
        for o in objects:
            category = o['category']
            if category == 'Player' and o['width'] > 0 and o['height'] > 0:
                players.append(o)
            elif category == 'Princess':
                princess = o
            elif category == 'Lives':
                value = o['value']
                if self.lives is not None and value < self.lives:
                    lost = True
                self.lives = value
        if lost:
            self.route = None
            self.jump = None
            self.bombs = []
            self.bad = {}
            self.still = 0
            self.move_stall = 0
        if not players:
            self._track(objects, dt)
            self.missing += 1
            if self.missing > 3:
                self.route = None
                self.jump = None
            if self.ever_seen and self.missing <= 3:
                return 0
            action = 1 if step % 12 < 4 else 0
            if action == 1:
                self.fire_step = self.t
            return int(action)
        player = max(players, key=lambda o: o['width'] * o['height'])
        p = {'x': float(player['x']), 'y': float(player['y']),
             'cx': player['x'] + player['width'] * 0.5,
             'foot': float(player['y'] + player['height']),
             'w': float(player['width']), 'h': float(player['height']),
             'dx': 0.0, 'dy': 0.0, 'ground': False}
        previous = None if lost or self.missing > 3 else self.last
        self.missing = 0
        self.ever_seen = True
        if previous:
            elapsed = max(1, step - previous['step'])
            raw_x = p['cx'] - previous['cx']
            raw_y = p['foot'] - previous['foot']
            if abs(raw_y) > 35 or math.hypot(raw_x, raw_y) > 55 or elapsed > 5:
                self.route = None
                self.jump = None
                self.bombs = []
                self.still = 0
                self.move_stall = 0
                previous = None
            else:
                p['dx'], p['dy'] = raw_x / elapsed, raw_y / elapsed
                if previous['action'] in (3, 4) and 0.4 < abs(p['dx']) < 15:
                    self.speed = max(1.0, min(10.0, 0.85 * self.speed + 0.15 * abs(p['dx'])))
                if (previous['action'] in (2, 5) and self.jump is None
                        and 0.3 < abs(p['dy']) < 12 and abs(p['dx']) < 3):
                    self.climb_speed = max(1.0, min(9.0, 0.85 * self.climb_speed + 0.15 * abs(p['dy'])))
                self.still = self.still + 1 if abs(p['dx']) + abs(p['dy']) < 0.4 else 0
                if previous['action'] in (3, 4) and abs(p['dx']) < 0.35:
                    self.move_stall += 1
                else:
                    self.move_stall = 0
                if (previous['action'] == 1 and previous['ground'] and p['dy'] < -0.7
                        and self.jump is None):
                    self.jump = {'base': previous['foot'], 'start': previous['step'],
                                 'age': elapsed, 'peak': max(0.0, previous['foot'] - p['foot'])}
                    drift = p['dx'] * self.face
                    self.fire_drift = max(-10.0, min(10.0, 0.5 * self.fire_drift + 0.5 * drift))
        if self.jump:
            j = self.jump
            j['age'] = self.t - j['start']
            j['peak'] = max(j['peak'], j['base'] - p['foot'])
            grabbed = (self.route is not None and self.route['kind'] == 'climb'
                       and self.route['phase'] == 'climb' and previous is not None
                       and previous['action'] in (2, 5) and abs(p['dy']) > 0.3)
            landed = j['age'] >= 2 and p['foot'] >= j['base'] - 1 and p['dy'] >= -0.2
            if landed:
                if 3 <= j['age'] <= 20 and j['peak'] > 4:
                    self.jump_height = max(6.0, min(38.0, 0.35 * self.jump_height + 0.65 * j['peak']))
                    self.jump_length = max(3.0, min(20.0, 0.35 * self.jump_length + 0.65 * j['age']))
                self.jump = None
            elif grabbed or j['age'] > 24 or p['foot'] > j['base'] + 12:
                self.jump = None
        self._track(objects, dt)
        floors, ladders, signature = self._world(objects, p)
        if signature != self.layout:
            if self.layout is not None:
                self.jump = None
            self.layout = signature
            self.route = None
            self.bad = {}
        fi, distance = self._nearest(floors, p['cx'], p['foot'])
        f = floors[fi]
        horizontal_gap = max(f['a'] - p['cx'], p['cx'] - f['b'], 0.0)
        if (self.jump is None and previous is not None and abs(p['dy']) < 0.6
                and horizontal_gap < 2 and abs(p['foot'] - f['stand']) < max(10, p['h'] * 0.85)
                and (previous['action'] in (3, 4) and abs(p['dx']) > 0.3
                     or previous['action'] == 0 and distance < 5)):
            sample = max(-6.0, min(f['h'] + 14.0, p['foot'] - f['y']))
            offset = self.offsets.get(f['key'], f['stand'] - f['y'])
            self.offsets[f['key']] = 0.8 * offset + 0.2 * sample
            f['stand'] = f['y'] + self.offsets[f['key']]
        if (self.jump and self.jump['age'] >= 3 and abs(p['dy']) < 0.35
                and abs(p['foot'] - f['stand']) < 3 and previous
                and previous['action'] in (0, 3, 4)):
            self.jump = None
        p['ground'] = self.jump is None and abs(p['foot'] - f['stand']) <= 6 and horizontal_gap <= p['w'] * 0.4
        base = self.jump['base'] if self.jump else p['foot']
        p['floor'] = self._nearest(floors, p['cx'], base)[0]
        nav = self._navigate(p, floors, ladders, princess)
        if (nav in (3, 4) and self.move_stall >= 4 and p['ground']
                and self.t - self.fire_step > 4):
            nav = 1
            if self.move_stall >= 12:
                if self.route and self.route['kind'] == 'climb':
                    self.bad[self.route['key']] = self.t + 70
                self.route = None
        if (self.still >= 10 and self.t - self.fire_step > 7 and p['ground']
                and not (self.route and self.route['kind'] == 'climb' and self.route['started'])):
            nav = 1
        if (not self.probed and step >= 5 and nav in (3, 4) and p['ground']
                and self.t - self.fire_step > 4):
            floor = floors[p['floor']]
            safe = all(abs(b['x'] - p['cx']) > 52 or abs(b['y'] - (p['foot'] - p['h'] * 0.5)) > 45
                       for b in self.bombs)
            room = floor['a'] + 12 < p['cx'] < floor['b'] - 12
            far_ladder = not self.route or self.route['kind'] != 'climb' or abs(self.route['x'] - p['cx']) > 20
            if safe and room and far_ladder:
                nav = 1
        if nav == 1 and self.t - self.fire_step < 3:
            nav = 0
        action = self._avoid(nav, p, floors)
        return self._commit(action, p)
