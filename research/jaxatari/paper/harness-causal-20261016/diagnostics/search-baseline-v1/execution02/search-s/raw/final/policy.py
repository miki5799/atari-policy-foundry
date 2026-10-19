import heapq


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.t = -1
        self.prev = None
        self.last_action = 0
        self.previous_bombs = []
        self.geom_sig = None
        self.floors = []
        self.ladders = []
        self.foot_offset = None
        self.walk_speed = 3.0
        self.climb_speed = 3.0
        self.jump_duration = 7.0
        self.jump_range = 24.0
        self.jump_samples = 0
        self.range_samples = 0
        self.jump = None
        self.climb = None
        self.target = None
        self.last_goal_key = None
        self.last_ground = None
        self.bad = {}
        self.probe = 0
        self.attempts = 0
        self.ladder_bias = 0.0
        self.missing = 0
        self.walk_stall = 0
        self.blocked_until = -1
        self.prep = False
        self.evade_dir = 0
        self.evade_until = -1
        self.princess_x = 80.0

    def _geometry(self, objects):
        platforms = []
        ladders = []
        for o in objects:
            if o['width'] <= 0 or o['height'] <= 0:
                continue
            r = (o['x'], o['y'], o['width'], o['height'])
            if o['category'] == 'Platform':
                platforms.append(r)
            elif o['category'] == 'Ladder':
                ladders.append(r)
        if not platforms:
            return
        sig = (tuple(sorted(platforms)), tuple(sorted(ladders)))
        if sig == self.geom_sig:
            return
        groups = []
        for r in sorted(platforms, key=lambda z: (z[1], z[0])):
            if not groups or r[1] - groups[-1][0] > 5:
                groups.append([float(r[1]), [r]])
            else:
                groups[-1][1].append(r)
        floors = []
        for y, rects in groups:
            runs = []
            for x, ry, w, h in rects:
                lo, hi = max(0.0, float(x)), min(160.0, float(x + w))
                if hi > lo:
                    runs.append((lo, hi))
            merged = []
            for lo, hi in sorted(runs):
                if merged and lo <= merged[-1][1] + 1.0:
                    merged[-1] = (merged[-1][0], max(hi, merged[-1][1]))
                else:
                    merged.append((lo, hi))
            if merged:
                floors.append({'y': y, 'segments': merged})
        if not floors:
            return
        links = []
        seen = set()
        for x, y, w, h in ladders:
            a = min(range(len(floors)), key=lambda i: abs(floors[i]['y'] - y))
            b = min(range(len(floors)), key=lambda i: abs(floors[i]['y'] - y - h))
            if a == b:
                inside = [i for i, f in enumerate(floors)
                          if y - 8 <= f['y'] <= y + h + 8]
                if len(inside) < 2:
                    continue
                a, b = min(inside), max(inside)
            if a > b:
                a, b = b, a
            cx = float(x) + w * 0.5
            for k in range(a, b):
                key = (cx, floors[k]['y'], floors[k + 1]['y'])
                if key not in seen:
                    seen.add(key)
                    links.append({'x': cx, 'top': k, 'bottom': k + 1, 'key': key})
        self.geom_sig = sig
        self.floors = floors
        self.ladders = links
        self.target = None
        self.climb = None
        self.last_ground = None
        self.last_goal_key = None
        self.bad = {}
        self.probe = 0
        self.attempts = 0

    def _has_support(self, floor, x, margin=0.0):
        if floor is None or not 0 <= floor < len(self.floors):
            return False
        return any(lo + margin <= x <= hi - margin
                   for lo, hi in self.floors[floor]['segments'])

    def _support(self, p, tolerance=3.5):
        best = None
        distance = tolerance + 0.01
        for i, f in enumerate(self.floors):
            d = abs(p['foot'] - f['y'])
            if d < distance and self._has_support(i, p['cx'], -1.0):
                best, distance = i, d
        return best

    def _near_floor(self, p):
        if not self.floors:
            return None
        return min(range(len(self.floors)),
                   key=lambda i: abs(p['foot'] - self.floors[i]['y'])
                   + (0.0 if self._has_support(i, p['cx'], -2.0) else 2.0))

    def _gaps(self, floor, x1, x2):
        if floor is None:
            return []
        segments = self.floors[floor]['segments']
        lo, hi = min(x1, x2), max(x1, x2)
        result = []
        for a, b in zip(segments, segments[1:]):
            left, right = a[1], b[0]
            if right - left > 2.0 and lo < right and hi > left:
                result.append((left, right))
        return result

    def _hcost(self, floor, x1, x2):
        cost = abs(x2 - x1) / max(1.0, self.walk_speed)
        segments = self.floors[floor]['segments']
        for x in (x1, x2):
            if x < segments[0][0] - 5 or x > segments[-1][1] + 5:
                cost += 100.0
        for left, right in self._gaps(floor, x1, x2):
            width = right - left
            if width > max(36.0, self.jump_range * 1.5):
                cost += 400.0
            elif width > max(10.0, self.jump_range - 5.0):
                cost += 30.0 + width
            else:
                cost += 5.0 + width * 0.12
        for b in self.previous_bombs:
            if min(x1, x2) < b['cx'] < max(x1, x2):
                if abs(b['y'] + b['h'] - self.floors[floor]['y']) < 8:
                    cost += 2.0
        return cost

    def _plan(self, floor, x):
        top_segments = self.floors[0]['segments']
        choices = []
        for lo, hi in top_segments:
            if hi - lo >= 4:
                choices.append(min(max(self.princess_x, lo + 2), hi - 2))
            else:
                choices.append((lo + hi) * 0.5)
        goal_x = min(choices, key=lambda z: abs(z - self.princess_x))
        nodes = [(floor, x, -1)]
        edges = [[]]
        for li, ladder in enumerate(self.ladders):
            a = len(nodes)
            nodes.append((ladder['top'], ladder['x'], li))
            nodes.append((ladder['bottom'], ladder['x'], li))
            edges.extend([[], []])
            height = self.floors[ladder['bottom']]['y'] - self.floors[ladder['top']]['y']
            cost = height / max(1.0, self.climb_speed) + 1.0
            if self.bad.get(ladder['key'], -1) > self.t:
                cost += 80.0
            edges[a + 1].append((a, cost))
            edges[a].append((a + 1, cost + 15.0))
        goal = len(nodes)
        nodes.append((0, goal_x, -2))
        edges.append([])
        for a in range(len(nodes)):
            for b in range(a + 1, len(nodes)):
                if nodes[a][0] == nodes[b][0]:
                    cost = self._hcost(nodes[a][0], nodes[a][1], nodes[b][1])
                    edges[a].append((b, cost))
                    edges[b].append((a, cost))
        distances = [float('inf')] * len(nodes)
        parents = [-1] * len(nodes)
        distances[0] = 0.0
        queue = [(0.0, 0)]
        while queue:
            distance, a = heapq.heappop(queue)
            if distance > distances[a] + 0.00001:
                continue
            if a == goal:
                break
            for b, cost in edges[a]:
                nd = distance + cost
                if nd + 0.00001 < distances[b]:
                    distances[b] = nd
                    parents[b] = a
                    heapq.heappush(queue, (nd, b))
        if distances[goal] < float('inf'):
            path = []
            at = goal
            while at >= 0:
                path.append(at)
                at = parents[at]
            path.reverse()
            for a, b in zip(path, path[1:]):
                if nodes[a][0] != nodes[b][0]:
                    li = nodes[a][2]
                    if li < 0:
                        li = nodes[b][2]
                    ladder = self.ladders[li]
                    return {'kind': 'ladder', 'key': ladder['key'],
                            'from': nodes[a][0], 'to': nodes[b][0],
                            'x': ladder['x'], 'since': self.t}
            if floor == 0:
                return {'kind': 'goal', 'key': ('goal', goal_x),
                        'from': floor, 'x': goal_x, 'since': self.t}
        options = []
        for ladder in self.ladders:
            if ladder['bottom'] == floor:
                dest, penalty = ladder['top'], 0.0
            elif ladder['top'] == floor:
                dest, penalty = ladder['bottom'], 30.0
            else:
                continue
            cost = self._hcost(floor, x, ladder['x']) + penalty
            if self.bad.get(ladder['key'], -1) > self.t:
                cost += 80.0
            options.append((cost, ladder, dest))
        if options:
            _, ladder, dest = min(options, key=lambda z: z[0])
            return {'kind': 'ladder', 'key': ladder['key'], 'from': floor,
                    'to': dest, 'x': ladder['x'], 'since': self.t}
        return {'kind': 'goal', 'key': ('goal', goal_x), 'from': floor,
                'x': goal_x, 'since': self.t}

    def _track_bombs(self, objects, dt):
        bombs = []
        for o in objects:
            if o['category'] not in ('Bomb', 'MagicBomb'):
                continue
            if o['width'] <= 0 or o['height'] <= 0:
                continue
            bombs.append({'category': o['category'], 'x': float(o['x']),
                          'y': float(o['y']), 'w': float(o['width']),
                          'h': float(o['height']),
                          'cx': o['x'] + o['width'] * 0.5,
                          'cy': o['y'] + o['height'] * 0.5,
                          'vx': 0.0, 'vy': 0.0, 'known': False})
        candidates = []
        for i, b in enumerate(bombs):
            for j, old in enumerate(self.previous_bombs):
                if b['category'] != old['category']:
                    continue
                dx, dy = b['cx'] - old['cx'], b['cy'] - old['cy']
                if abs(dx) > 25 * dt + 8 or abs(dy) > 35 * dt + 8:
                    continue
                ex = b['cx'] - old['cx'] - old['vx'] * dt
                ey = b['cy'] - old['cy'] - old['vy'] * dt
                candidates.append((ex * ex + ey * ey * 0.7, i, j))
        used_new, used_old = set(), set()
        for cost, i, j in sorted(candidates):
            if i in used_new or j in used_old:
                continue
            used_new.add(i)
            used_old.add(j)
            b, old = bombs[i], self.previous_bombs[j]
            vx = max(-20.0, min(20.0, (b['cx'] - old['cx']) / dt))
            vy = max(-24.0, min(24.0, (b['cy'] - old['cy']) / dt))
            if old['known'] and vx * old['vx'] >= 0:
                vx = vx * 0.75 + old['vx'] * 0.25
            if old['known'] and vy * old['vy'] >= 0:
                vy = vy * 0.75 + old['vy'] * 0.25
            b['vx'], b['vy'], b['known'] = vx, vy, True
        return bombs

    def _danger(self, p, bombs, direction):
        horizon = max(2.2, min(4.0, self.jump_duration * 0.48))
        pv = direction * self.walk_speed
        best = None
        best_time = 100.0
        for b in bombs:
            dx = b['cx'] - p['cx']
            rv = b['vx'] - pv
            radius = (p['w'] + b['w']) * 0.5 + 1.5
            if abs(rv) > 0.2:
                crossing = -dx / rv
                if crossing < -0.25:
                    if abs(dx) > radius + 2:
                        continue
                    crossing = 0.0
                crossing = max(0.0, crossing)
            else:
                crossing = 0.0 if abs(dx) < radius + 5 else 100.0
            if not b['known'] and abs(dx) < radius + 10:
                crossing = min(crossing, 1.7)
            if crossing > horizon + 0.4:
                continue
            ty = min(horizon, crossing)
            by = b['y'] + b['vy'] * ty
            lane = by + b['h'] >= p['y'] - 1 and by <= p['bottom'] + 2
            immediate = (b['y'] + b['h'] >= p['y'] - 1
                         and b['y'] <= p['bottom'] + 2
                         and abs(dx) <= radius + 3)
            if not lane and not immediate:
                continue
            if abs(dx) > radius + max(abs(rv), 0.5) * (horizon + 0.4) + 3:
                continue
            if b['known'] and rv * dx >= 0 and abs(dx) > radius + 4:
                continue
            falling = b['vy'] > 1.2 and b['y'] + b['h'] < p['bottom'] - 3
            rank = crossing - (0.15 if b['category'] == 'MagicBomb' else 0.0)
            if rank < best_time:
                best_time = rank
                best = {'bomb': b, 'time': crossing, 'falling': falling}
        return best

    def _motion(self, dx):
        if self.last_action == 3 and dx > 0.25:
            return 1
        if self.last_action == 4 and dx < -0.25:
            return -1
        return 0

    def _launch(self, p, floor, direction, kind, target):
        self.jump = {'start': self.t, 'x': p['cx'], 'foot': p['foot'],
                     'floor_y': self.floors[floor]['y'], 'dir': direction,
                     'kind': kind, 'target': target, 'rise': False, 'land': 0}
        self.climb = None
        self.prep = False
        self.walk_stall = 0

    def _flight(self, p, ground, dy):
        j = self.jump
        age = self.t - j['start']
        if p['foot'] < j['foot'] - 1.5 or dy < -0.8:
            j['rise'] = True
        landed = False
        if ground is not None and j['rise'] and age >= 3 and dy >= -0.25:
            same = abs(self.floors[ground]['y'] - j['floor_y']) < 5
            j['land'] += 1
            landed = same or j['land'] >= 2
        else:
            j['land'] = 0
        if landed:
            same = abs(self.floors[ground]['y'] - j['floor_y']) < 5
            if same and 3 <= age <= 20:
                if self.jump_samples == 0:
                    self.jump_duration = float(age)
                else:
                    self.jump_duration = self.jump_duration * 0.7 + age * 0.3
                self.jump_samples += 1
                distance = abs(p['cx'] - j['x'])
                if j['dir'] and distance >= 5:
                    estimate = max(distance, self.walk_speed * age * 0.8)
                    if self.range_samples == 0:
                        self.jump_range = estimate
                    else:
                        self.jump_range = self.jump_range * 0.7 + estimate * 0.3
                    self.range_samples += 1
                elif self.range_samples == 0:
                    self.jump_range = max(16.0, self.walk_speed * self.jump_duration)
            self.jump = None
            self.last_ground = ground
            if not same:
                self.target = None
                self.probe = 0
            return None
        if not j['rise'] and age >= 3:
            self.jump = None
            self.blocked_until = self.t + 3
            return None
        if age > 24:
            self.jump = None
            return None
        if age <= 1 and not j['rise']:
            return 1
        direction = j['dir']
        if not direction:
            return 0
        if direction * (p['cx'] - j['target']) >= -1.0:
            return 0
        return 3 if direction > 0 else 4

    def _advance_probe(self, p, climb):
        offsets = (0.0, -3.0, 3.0, -6.0, 6.0, -9.0, 9.0)
        tolerance = max(1.8, self.walk_speed * 0.55 + 0.25)
        for k in range(1, len(offsets) + 1):
            candidate = (self.probe + k) % len(offsets)
            x = climb['x'] + self.ladder_bias + offsets[candidate]
            if abs(x - p['cx']) > tolerance:
                self.probe = candidate
                break
        self.attempts += 1
        if self.attempts >= 9:
            self.bad[climb['key']] = self.t + 120
            self.target = None
            self.attempts = 0

    def _start_climb(self, target):
        action = 2 if target['to'] < target['from'] else 5
        self.climb = {'from': target['from'], 'to': target['to'],
                      'x': target['x'], 'key': target['key'], 'action': action,
                      'age': 0, 'started': False, 'still': 0}
        return action

    def _climbing(self, p, ground, dx, dy):
        c = self.climb
        c['age'] += 1
        sign = -1 if c['action'] == 2 else 1
        progress = sign * dy
        if progress > 0.2 and abs(dx) <= max(2.5, self.walk_speed * 0.7):
            if not c['started']:
                observed_bias = max(-4.0, min(4.0, p['cx'] - c['x']))
                self.ladder_bias = self.ladder_bias * 0.5 + observed_bias * 0.5
            c['started'] = True
            c['still'] = 0
            if progress < 12:
                self.climb_speed = self.climb_speed * 0.85 + progress * 0.15
        else:
            c['still'] += 1
        destination_y = self.floors[c['to']]['y']
        reached = (ground == c['to'] and
                   ((sign < 0 and p['foot'] <= destination_y + 0.75)
                    or (sign > 0 and p['foot'] >= destination_y - 0.75)))
        if c['started'] and reached:
            self.last_ground = c['to']
            self.climb = None
            self.target = None
            self.probe = 0
            self.attempts = 0
            return None
        if c['started'] and c['still'] >= 3:
            near = self._near_floor(p)
            if near is not None and abs(p['foot'] - self.floors[near]['y']) <= 10:
                gap = p['bottom'] - self.floors[near]['y']
                if abs(gap) <= 10:
                    self.foot_offset = gap
                    p['foot'] = p['bottom'] - gap
                self.last_ground = near
                self.climb = None
                self.target = None
                self.probe = 0
                self.attempts = 0
                return None
        if not c['started'] and c['age'] >= 3:
            self._advance_probe(p, c)
            self.climb = None
            return None
        if c['age'] > 60:
            self.bad[c['key']] = self.t + 100
            self.climb = None
            self.target = None
            return None
        return c['action']

    def _emit(self, action, p, bombs):
        self.last_action = int(action)
        self.prev = p
        self.previous_bombs = bombs
        return int(action)

    def _fallback(self, p, objects, bombs, dx, dy):
        candidates = [o for o in objects if o['category'] == 'Ladder']
        if candidates:
            ladder = min(candidates, key=lambda o:
                         abs(o['y'] + o['height'] - p['foot']) * 3
                         + abs(o['x'] + o['width'] * 0.5 - p['cx']))
            target = ladder['x'] + ladder['width'] * 0.5
        else:
            target = self.princess_x
        direction = 1 if target > p['cx'] + 2 else -1 if target < p['cx'] - 2 else 0
        if abs(dy) < 0.5 and self._danger(p, bombs, self._motion(dx)):
            return 1
        if direction:
            return 3 if direction > 0 else 4
        return 2

    def act(self, observation):
        step = observation['episode_step']
        if step <= self.t:
            self.reset()
        dt = max(1, step - self.t) if self.t >= 0 else 1
        self.t = step
        objects = observation['objects']
        self._geometry(objects)
        bombs = self._track_bombs(objects, dt)
        for o in objects:
            if o['category'] == 'Princess':
                self.princess_x = o['x'] + o['width'] * 0.5
        players = [o for o in objects if o['category'] == 'Player'
                   and o['width'] > 0 and o['height'] > 0]
        if not players:
            self.missing += 1
            self.jump = None
            self.climb = None
            self.target = None
            self.prep = False
            action = 1 if self.missing % 40 == 0 else 0
            return self._emit(action, None, bombs)
        if self.prev is not None and len(players) > 1:
            o = min(players, key=lambda z: abs(z['x'] - self.prev['x'])
                    + abs(z['y'] - self.prev['y']))
        else:
            o = players[0]
        p = {'x': float(o['x']), 'y': float(o['y']),
             'w': float(o['width']), 'h': float(o['height']),
             'cx': o['x'] + o['width'] * 0.5,
             'bottom': float(o['y'] + o['height'])}
        old = self.prev
        dx = p['cx'] - old['cx'] if old is not None else 0.0
        dy = p['y'] - old['y'] if old is not None else 0.0
        teleport = old is not None and (abs(dx) > 30 or dy > 20 or abs(dy) > 55)
        if self.missing or teleport:
            self.jump = None
            self.climb = None
            self.target = None
            self.last_ground = None
            self.prep = False
            self.probe = 0
            self.attempts = 0
            self.walk_stall = 0
            self.evade_until = -1
            self.last_action = 0
            old = None
            dx = dy = 0.0
        self.missing = 0
        if self.foot_offset is None:
            self.foot_offset = 0.0
            if self.floors:
                f = min(self.floors, key=lambda z: abs(p['bottom'] - z['y']))
                gap = p['bottom'] - f['y']
                if abs(gap) <= 10:
                    self.foot_offset = gap
        p['foot'] = p['bottom'] - self.foot_offset
        if (old is not None and self.last_action in (3, 4)
                and abs(dy) < 0.6 and 0.3 <= abs(dx) / dt <= 10):
            measured = abs(dx) / dt
            self.walk_speed = max(1.0, min(9.0, self.walk_speed * 0.75 + measured * 0.25))
            if self.range_samples == 0:
                self.jump_range = max(18.0, self.walk_speed * self.jump_duration)
        if (self.jump is None and self.climb is None and old is not None
                and self.last_action in (3, 4) and abs(dx) < 0.25 and abs(dy) < 0.4):
            self.walk_stall += 1
        else:
            self.walk_stall = 0
        ground = self._support(p)
        if self.jump is not None:
            action = self._flight(p, ground, dy)
            if action is not None:
                return self._emit(action, p, bombs)
            ground = self._support(p)
        if self.climb is not None:
            action = self._climbing(p, ground, dx, dy)
            if action is not None:
                return self._emit(action, p, bombs)
            ground = self._support(p)
        if not self.floors:
            action = self._fallback(p, objects, bombs, dx, dy)
            return self._emit(action, p, bombs)
        if ground is not None:
            floor = ground
            self.last_ground = ground
            if abs(dy) < 0.2 and self.last_action not in (1, 2, 5):
                gap = p['bottom'] - self.floors[ground]['y']
                if abs(gap - self.foot_offset) <= 2 and abs(gap) <= 10:
                    self.foot_offset = self.foot_offset * 0.95 + gap * 0.05
                    p['foot'] = p['bottom'] - self.foot_offset
        elif (self.last_ground is not None
              and abs(p['foot'] - self.floors[self.last_ground]['y']) < 14):
            floor = self.last_ground
        else:
            floor = self._near_floor(p)
        if self.prep:
            self.prep = False
            if floor > 0 and ground is not None:
                self._launch(p, floor, 0, 'bomb', p['cx'])
                return self._emit(1, p, bombs)
        if self.target is not None:
            valid = self.target['from'] == floor
            if self.target['kind'] == 'ladder':
                valid = valid and any(l['key'] == self.target['key'] for l in self.ladders)
                if self.t - self.target['since'] > 110:
                    self.bad[self.target['key']] = self.t + 120
                    valid = False
            if not valid:
                self.target = None
        if self.target is None:
            self.target = self._plan(floor, p['cx'])
            if self.target['key'] != self.last_goal_key:
                self.probe = 0
                self.attempts = 0
            self.last_goal_key = self.target['key']
        target = self.target
        tx = target['x']
        if target['kind'] == 'ladder':
            offsets = (0.0, -3.0, 3.0, -6.0, 6.0, -9.0, 9.0)
            tx += self.ladder_bias + offsets[self.probe]
        tolerance = max(1.5, min(4.5, self.walk_speed * 0.55 + 0.5))
        delta = tx - p['cx']
        aligned = abs(delta) <= tolerance
        if (old is not None and self.last_action in (3, 4)
                and (old['cx'] - tx) * (p['cx'] - tx) <= 0
                and abs(delta) <= self.walk_speed + 0.5):
            aligned = True
        intended = 0 if aligned else 1 if delta > 0 else -1
        motion = self._motion(dx)
        gap = None
        if intended:
            gaps = self._gaps(floor, p['cx'], tx)
            if gaps:
                gap = min(gaps, key=lambda z: z[0]) if intended > 0 else max(gaps, key=lambda z: z[1])
        if self.evade_until > self.t:
            nx = p['cx'] + self.evade_dir * self.walk_speed
            if self._has_support(floor, nx, 1.0) and not self._gaps(floor, p['cx'], nx):
                return self._emit(3 if self.evade_dir > 0 else 4, p, bombs)
        danger = None
        if floor > 0 and self.t >= self.blocked_until:
            danger = self._danger(p, bombs, motion if motion else intended)
            if danger is not None and not motion and intended:
                stationary = self._danger(p, bombs, 0)
                if stationary is not None:
                    danger = stationary
                elif danger['time'] > 1.2:
                    danger = None
        if danger is not None:
            if danger['falling']:
                b = danger['bomb']
                predicted = b['cx'] + b['vx'] * min(2.0, danger['time'])
                away = -1 if predicted >= p['cx'] else 1
                nx = p['cx'] + away * self.walk_speed * 2
                if self._has_support(floor, nx, 1.0) and not self._gaps(floor, p['cx'], nx):
                    self.evade_dir = away
                    self.evade_until = self.t + 2
                    return self._emit(3 if away > 0 else 4, p, bombs)
            direction = motion
            distance = max(self.jump_range, self.walk_speed * self.jump_duration)
            landing = p['cx'] + direction * distance
            if (direction and not self._has_support(floor, landing, 1.0)
                    and danger['time'] > 1.4 and ground is not None):
                self.prep = True
                return self._emit(0, p, bombs)
            self._launch(p, floor, direction, 'bomb', landing)
            return self._emit(1, p, bombs)
        if gap is not None and floor > 0:
            left, right = gap
            lip = left if intended > 0 else right
            distance = intended * (lip - p['cx'])
            lead = max(self.walk_speed + 1.0, min(9.0, self.walk_speed * 1.3 + 1.0))
            if distance <= lead and self.t >= self.blocked_until:
                action = 3 if intended > 0 else 4
                if motion == intended:
                    landing = right + p['w'] * 0.5 + 1 if intended > 0 else left - p['w'] * 0.5 - 1
                    self._launch(p, floor, intended, 'gap', landing)
                    return self._emit(1, p, bombs)
                if distance > self.walk_speed + 2:
                    return self._emit(action, p, bombs)
                back = p['cx'] - intended * self.walk_speed
                if self._has_support(floor, back, 0.0):
                    return self._emit(4 if intended > 0 else 3, p, bombs)
                self._launch(p, floor, motion, 'gap', tx)
                return self._emit(1, p, bombs)
        if target['kind'] == 'ladder' and aligned:
            return self._emit(self._start_climb(target), p, bombs)
        if self.walk_stall >= 5:
            if target['kind'] == 'ladder' and abs(delta) <= 9:
                return self._emit(self._start_climb(target), p, bombs)
            if floor > 0 and ground is not None and self.t >= self.blocked_until:
                direction = motion
                landing = p['cx'] + direction * self.jump_range
                self._launch(p, floor, direction, 'unstick', landing)
                return self._emit(1, p, bombs)
            if floor == 0:
                return self._emit(2, p, bombs)
        if intended:
            return self._emit(3 if intended > 0 else 4, p, bombs)
        return self._emit(2, p, bombs)
