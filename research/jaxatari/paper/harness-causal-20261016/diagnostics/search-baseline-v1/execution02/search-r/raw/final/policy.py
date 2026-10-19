class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.geometry = None
        self.rows = []
        self.edges = []
        self.all_edges = []
        self.pitch = 24.0
        self.offset = 0.0
        self.offset_samples = []
        self.walk_samples = []
        self.speed = 4.0
        self.climb_speed = 2.0
        self.jump_time = 8.0
        self.jump_height = 18.0
        self.jump_range = 0.0
        self.jump_samples = 0
        self.bomb_speed = 4.0
        self.bombs = []
        self.flow = {}
        self.bias = {}
        self.global_bias = 0.0
        self.failures = {}
        self.blocked = {}
        self.nojump = {}
        self.princess = None
        self.last_lives = None
        self.last_bonus = None
        self.last_step = -1
        self.last_action = 0
        self.prev = None
        self.last_ground = False
        self.dx = 0.0
        self.dy = 0.0
        self.flat_ticks = 0
        self.still = 0
        self.missing = 0
        self._clear_motion()

    def _clear_motion(self):
        self.jump = None
        self.climb = None
        self.goal = None
        self.runup = None
        self.pending = None
        self.avoid = None
        self.recovery = 0
        self.walk_stuck = 0
        self.last_ground = False

    @staticmethod
    def _sign(x):
        return 1 if x > 0 else (-1 if x < 0 else 0)

    @staticmethod
    def _median(values):
        a = sorted(values)
        return a[len(a) // 2]

    @staticmethod
    def _box(o):
        w, h = float(o['width']), float(o['height'])
        return {'x': float(o['x']) + w / 2.0, 'y': float(o['y']),
                'f': float(o['y']) + h, 'w': w, 'h': h}

    def _finish(self, action, p, step, grounded=False):
        self.prev = p
        self.last_step = step
        self.last_action = int(action)
        self.last_ground = bool(grounded)
        return int(action)

    def _nearest(self, foot):
        return min(range(len(self.rows)),
                   key=lambda i: abs(foot - self.rows[i]['y'] - self.offset))

    def _supported(self, row, x, margin=1.0):
        return any(a + margin <= x <= b - margin
                   for a, b in self.rows[row]['spans'])

    def _can_walk(self, row, p, direction):
        return self._supported(row, p['x'] + direction * self.speed, 0.6)

    def _gaps(self, row, a, b):
        lo, hi = min(a, b), max(a, b)
        return [(x, y) for x, y in self.rows[row]['gaps']
                if x < hi - 0.1 and y > lo + 0.1]

    def _reach(self):
        if self.jump_range > 0.0:
            return self.jump_range
        return max(12.0, self.speed * self.jump_time * 0.92)

    def _build(self, platforms, ladders):
        pp = tuple(sorted(set((o['x'], o['y'], o['width'], o['height'])
                              for o in platforms
                              if o['width'] > 0 and o['height'] > 0)))
        ll = tuple(sorted(set((o['x'], o['y'], o['width'], o['height'])
                              for o in ladders
                              if o['width'] > 0 and o['height'] > 0)))
        key = (pp, ll)
        if not pp or key == self.geometry:
            return
        if self.geometry is not None:
            self._clear_motion()
        groups = []
        for x, y, w, h in sorted(pp, key=lambda z: (z[1], z[0])):
            if groups and abs(groups[-1]['y'] - y) <= 3.0:
                g = groups[-1]
                g['sum'] += float(y * w)
                g['weight'] += w
                g['y'] = g['sum'] / g['weight']
                g['spans'].append((float(x), float(x + w)))
            else:
                groups.append({'y': float(y), 'sum': float(y * w),
                               'weight': w,
                               'spans': [(float(x), float(x + w))]})
        self.rows = []
        for g in groups:
            spans = []
            for a, b in sorted(g['spans']):
                if spans and a <= spans[-1][1] + 0.5:
                    spans[-1][1] = max(spans[-1][1], b)
                else:
                    spans.append([a, b])
            gaps = [(spans[i][1], spans[i + 1][0])
                    for i in range(len(spans) - 1)
                    if spans[i + 1][0] - spans[i][1] >= 2.0]
            self.rows.append({'y': g['y'], 'spans': spans, 'gaps': gaps})
        if len(self.rows) > 1:
            self.pitch = self._median([self.rows[i + 1]['y'] - self.rows[i]['y']
                                       for i in range(len(self.rows) - 1)])
        self.edges = [[] for _ in self.rows]
        self.all_edges = []
        seen = set()
        if len(self.rows) > 1:
            for x, y, w, h in ll:
                xc = x + w / 2.0
                bottom = y + h
                first = min(range(len(self.rows)),
                            key=lambda i: abs(self.rows[i]['y'] - y))
                last = min(range(len(self.rows)),
                           key=lambda i: abs(self.rows[i]['y'] - bottom))
                if last > first and h >= 0.8 * (self.rows[last]['y'] - self.rows[first]['y']):
                    pairs = list(range(first, last))
                else:
                    def error(i):
                        upper = self.rows[i]['y']
                        lower = self.rows[i + 1]['y']
                        return (abs(y - upper) + abs(bottom - lower)
                                + 0.6 * abs((y + bottom) - (upper + lower)))
                    pairs = [min(range(len(self.rows) - 1), key=error)]
                for i in pairs:
                    upper, lower = self.rows[i]['y'], self.rows[i + 1]['y']
                    ek = (round(xc, 1), round(upper, 1), round(lower, 1))
                    if ek in seen:
                        continue
                    seen.add(ek)
                    edge = {'x': float(xc), 'w': float(w), 'u': i, 'l': i + 1,
                            'upper': upper, 'lower': lower, 'key': ek}
                    self.edges[i + 1].append(edge)
                    self.all_edges.append(edge)
        self.geometry = key

    def _aim(self, edge):
        return edge['x'] + self.bias.get(edge['key'], self.global_bias)

    def _goal_x(self, row):
        x = self.princess['x'] if self.princess is not None else 120.0
        choices = []
        for a, b in self.rows[row]['spans']:
            if b - a < 6.0:
                choices.append((a + b) / 2.0)
            else:
                choices.append(max(a + 3.0, min(b - 3.0, x)))
        return min(choices, key=lambda z: abs(z - x))

    def _travel(self, row, a, b):
        cost = abs(a - b) / max(1.0, self.speed)
        reach = self._reach()
        for x, y in self._gaps(row, a, b):
            cost += 10.0 + (y - x) * 0.2
            if y - x > reach * 0.9:
                cost += 45.0 + (y - x - reach * 0.9) * 2.0
        if not self._supported(row, b, 0.0):
            cost += 20.0
        return cost

    def _choose_goal(self, row, x, step):
        if self.goal is not None:
            if self.goal['row'] != row:
                self.goal = None
            elif step - self.goal['start'] > 180:
                e = self.goal['edge']
                if e is not None:
                    self.failures[e['key']] = self.failures.get(e['key'], 0) + 1
                self.goal = None
        if self.goal is None:
            memo = {}
            def solve(r, pos):
                mk = (r, round(pos, 2))
                if mk in memo:
                    return memo[mk]
                best = (r, self._travel(r, pos, self._goal_x(r)), None)
                for e in self.edges[r]:
                    aim = self._aim(e)
                    top, tail, unused = solve(e['u'], aim)
                    cost = self._travel(r, pos, aim) + tail
                    cost += (e['lower'] - e['upper']) / max(0.8, self.climb_speed) + 2.0
                    cost += min(70.0, self.failures.get(e['key'], 0) * 12.0)
                    if self.blocked.get(e['key'], -1) > step:
                        cost += 45.0
                    candidate = (top, cost, e)
                    if candidate[:2] < best[:2]:
                        best = candidate
                memo[mk] = best
                return best
            top, cost, edge = solve(row, x)
            self.goal = {'row': row, 'edge': edge, 'start': step}
        edge = self.goal['edge']
        target = self._aim(edge) if edge is not None else self._goal_x(row)
        return target, edge

    def _track(self, objects, dt):
        current = []
        for o in objects:
            b = self._box(o)
            b['cat'] = o['category']
            current.append(b)
        candidates = []
        for i, b in enumerate(current):
            for j, old in enumerate(self.bombs):
                error = abs(b['x'] - old['x'] - old['vx'] * dt)
                error += 0.65 * abs(b['y'] - old['y'] - old['vy'] * dt)
                if b['cat'] != old['cat']:
                    error += 8.0
                if error <= 35.0 * dt:
                    candidates.append((error, i, j))
        matched, used = {}, set()
        for error, i, j in sorted(candidates):
            if i not in matched and j not in used:
                matched[i] = j
                used.add(j)
        result = []
        for i, b in enumerate(current):
            b.update(vx=0.0, vy=0.0, age=1)
            if i in matched:
                old = self.bombs[matched[i]]
                vx = (b['x'] - old['x']) / dt
                vy = (b['y'] - old['y']) / dt
                if abs(vx) <= 14.0 and -24.0 <= vy <= 28.0:
                    b['age'] = old['age'] + 1
                    b['vx'] = vx if old['age'] < 2 or vx * old['vx'] < 0 else 0.85 * vx + 0.15 * old['vx']
                    b['vy'] = 0.85 * vy + 0.15 * old['vy']
            if self.rows:
                row = self._nearest(b['f'])
                floor = self.rows[row]['y'] + self.offset
                fk = round(self.rows[row]['y'], 1)
                if abs(b['f'] - floor) < 10.0:
                    if b['age'] == 1:
                        b['vx'] = self.flow.get(fk, 0.0)
                    elif abs(b['vy']) < 1.8 and abs(b['vx']) > 0.5:
                        self.flow[fk] = b['vx']
                        self.bomb_speed = 0.95 * self.bomb_speed + 0.05 * abs(b['vx'])
            result.append(b)
        self.bombs = result

    def _rolling(self, p, player_vx):
        best = None
        for b in self.bombs:
            if not (-max(12.0, b['h'] + 3.0) <= b['f'] - p['f'] <= 8.0):
                continue
            if b['vy'] > 2.5 and b['f'] < p['f'] - 3.0:
                continue
            dx = b['x'] - p['x']
            vx = b['vx']
            if b['age'] < 2 and abs(vx) < 0.3:
                vx = -self._sign(dx) * max(2.5, self.bomb_speed)
            rv = vx - player_vx
            radius = (p['w'] + b['w']) / 2.0 + 1.5
            if abs(dx) <= radius:
                enter, center = 0.0, 0.0
            elif dx * rv < 0.0 and abs(rv) > 0.15:
                center = -dx / rv
                enter = max(0.0, (abs(dx) - radius) / abs(rv))
            else:
                continue
            if center > 10.0:
                continue
            threat = {'bomb': b, 'enter': enter, 'center': center, 'vx': vx}
            if best is None or enter < best['enter']:
                best = threat
        return best

    def _falling(self, p, player_vx):
        best = None
        for b in self.bombs:
            vy = b['vy']
            if vy <= 1.2:
                continue
            t0 = (p['y'] - b['f'] - 2.0) / vy
            t1 = (p['f'] - b['y'] + 1.0) / vy
            if t1 < 0.0 or t0 > 3.0:
                continue
            t = max(0.0, t0)
            bx = b['x'] + b['vx'] * t
            px = p['x'] + player_vx * t
            radius = (p['w'] + b['w']) / 2.0 + 2.0
            if abs(bx - px) < radius:
                threat = {'bomb': b, 'time': t, 'x': bx}
                if best is None or t < best['time']:
                    best = threat
        return best

    def _running(self):
        if self.last_action == 3 and self.dx > 0.4:
            return 1
        if self.last_action == 4 and self.dx < -0.4:
            return -1
        return 0

    def _can_jump(self, row, step):
        return row > 0 and step >= self.nojump.get(round(self.rows[row]['y'], 1), -1)

    def _start_jump(self, p, row, direction, step, reason, far=None):
        self.jump = {'start': step, 'x': p['x'], 'base': p['f'],
                     'floor': self.rows[row]['y'], 'dir': direction,
                     'minimum': p['f'], 'air': False, 'idle': 0,
                     'reason': reason, 'far': far, 'braked': False}
        self.climb = None
        self.pending = None
        self.runup = None
        self.avoid = None
        return 1

    def _jump_action(self, p, step):
        j = self.jump
        age = step - j['start']
        j['minimum'] = min(j['minimum'], p['f'])
        if p['f'] < j['base'] - 2.0:
            j['air'] = True
        j['idle'] = j['idle'] + 1 if abs(self.dy) < 0.35 else 0
        row = self._nearest(p['f'])
        floor = self.rows[row]['y'] + self.offset
        same = abs(p['f'] - j['base']) <= 3.0 and self.dy >= -0.3
        other = (abs(p['f'] - floor) <= 3.5 and j['idle'] >= 2
                 and abs(self.rows[row]['y'] - j['floor']) > self.pitch * 0.5)
        if j['air'] and age >= 3 and (same or other):
            if same and not other:
                height = j['base'] - j['minimum']
                if height >= 5.0:
                    duration = max(3.0, min(15.0, float(age)))
                    height = max(6.0, min(38.0, height))
                    if self.jump_samples == 0:
                        self.jump_time, self.jump_height = duration, height
                    else:
                        self.jump_time = 0.7 * self.jump_time + 0.3 * duration
                        self.jump_height = 0.7 * self.jump_height + 0.3 * height
                    distance = abs(p['x'] - j['x']) - 0.25 * self.speed
                    if j['dir'] and not j['braked'] and 8.0 <= distance <= 80.0:
                        self.jump_range = distance if self.jump_range <= 0 else 0.7 * self.jump_range + 0.3 * distance
                    self.jump_samples += 1
            else:
                self.goal = None
            self.jump = None
            return None
        if not j['air'] and age >= 3:
            self.nojump[round(j['floor'], 1)] = step + 25
            self.jump = None
            return None
        if age > max(18.0, self.jump_time * 2.2) or p['f'] > j['base'] + 10.0:
            self.jump = None
            return None
        direction = j['dir']
        if direction:
            spans = self.rows[row]['spans']
            nextx = p['x'] + direction * self.speed
            brake = nextx < spans[0][0] + 2.0 or nextx > spans[-1][1] - 2.0
            if j['reason'] == 'gap' and j['far'] is not None:
                if direction * (p['x'] - j['far']) >= 3.0:
                    brake = True
            elif age >= self.jump_time * 0.5:
                if self._supported(row, p['x'], 2.0) and not self._supported(row, nextx, 1.0):
                    brake = True
            if brake:
                j['braked'] = True
                return 0
            return 3 if direction > 0 else 4
        return 0

    def _begin_climb(self, p, edge, step, moving=False):
        self.climb = {'edge': edge, 'start': step, 'try_start': step,
                      'base': p['f'], 'moving': moving, 'idle': 0,
                      'phase': 'try', 'tried': [], 'target': p['x']}
        self.runup = None
        return 2

    def _climb_action(self, p, step):
        c = self.climb
        e = c['edge']
        progress = c['base'] - p['f']
        if not c['moving'] and progress > 1.2:
            c['moving'] = True
            difference = max(-8.0, min(8.0, p['x'] - e['x']))
            self.bias[e['key']] = difference
            self.global_bias = max(-6.0, min(6.0, 0.75 * self.global_bias + 0.25 * difference))
            self.failures[e['key']] = 0
            self.blocked[e['key']] = -1
        if c['moving']:
            c['idle'] = c['idle'] + 1 if abs(self.dy) < 0.35 else 0
            target = e['upper'] + self.offset
            row = self._nearest(p['f'])
            near_floor = abs(p['f'] - self.rows[row]['y'] - self.offset) <= 5.0
            done = p['f'] < target - 4.0
            done = done or (c['idle'] >= 2 and p['f'] <= target + 5.0)
            done = done or (c['idle'] >= 3 and progress > self.pitch * 0.5 and near_floor)
            if done:
                self.climb = None
                self.goal = None
                return None
            limit = max(45.0, (e['lower'] - e['upper']) / max(0.8, self.climb_speed) * 3.0 + 15.0)
            if c['idle'] >= 7 or step - c['start'] > limit:
                self.climb = None
                self.goal = None
                if progress > 5.0 and abs(p['f'] - self.rows[row]['y'] - self.offset) < 8.0:
                    return None
                self.failures[e['key']] = self.failures.get(e['key'], 0) + 1
                self.recovery = 3
                return 5
            return 2
        if c['phase'] == 'adjust':
            delta = c['target'] - p['x']
            if abs(delta) > max(1.4, self.speed * 0.55):
                direction = self._sign(delta)
                if self._can_walk(e['l'], p, direction):
                    return 3 if direction > 0 else 4
                c['tried'].append(c['target'])
                c['phase'] = 'try'
                c['try_start'] = step - 3
            else:
                c['phase'] = 'try'
                c['try_start'] = step
                c['base'] = p['f']
                return 2
        if step - c['try_start'] < 3:
            return 2
        c['tried'].append(p['x'])
        ideal = self._aim(e)
        radius = max(7.0, (e['w'] + p['w']) / 2.0 + 2.0)
        candidates = []
        for k in range(-3, 4):
            x = p['x'] + k * self.speed
            if abs(x - ideal) > radius:
                continue
            if any(abs(x - old) < max(1.0, self.speed * 0.6) for old in c['tried']):
                continue
            if self._supported(e['l'], x, 0.7):
                candidates.append(x)
        if not candidates or len(c['tried']) >= 7:
            n = self.failures.get(e['key'], 0) + 1
            self.failures[e['key']] = n
            self.blocked[e['key']] = step + min(80, 20 * n)
            self.climb = None
            self.goal = None
            return None
        c['target'] = min(candidates, key=lambda x: abs(x - ideal))
        c['phase'] = 'adjust'
        direction = self._sign(c['target'] - p['x'])
        return 3 if direction > 0 else 4

    def _dodge(self, p, row, threat_x, step, preferred=0):
        choices = []
        for direction in (-1, 1):
            if self._can_walk(row, p, direction):
                future = p['x'] + direction * self.speed * 2.0
                score = abs(future - threat_x) + (1.0 if direction == preferred else 0.0)
                choices.append((score, direction))
        if not choices:
            return None
        direction = max(choices)[1]
        self.avoid = (direction, step + 2)
        self.climb = None
        self.pending = None
        return 3 if direction > 0 else 4

    def _defend(self, p, row, direction, step, at_ladder=False):
        falling = self._falling(p, direction * self.speed)
        if falling is not None:
            action = self._dodge(p, row, falling['x'], step, direction)
            if action is not None:
                return action
        running = self._running()
        walking_threat = self._rolling(p, direction * self.speed)
        jumping_threat = self._rolling(p, running * self.speed)
        lead = max(1.8, min(4.2, self.jump_time * 0.45))
        ready = jumping_threat is not None and (jumping_threat['center'] <= lead + 0.45 or jumping_threat['enter'] <= 1.0)
        if walking_threat is not None and walking_threat['enter'] <= 0.9:
            ready = True
        threat = jumping_threat if jumping_threat is not None else walking_threat
        if ready and threat is not None:
            if self._can_jump(row, step):
                landing = p['x'] + running * self._reach()
                if running and not self._supported(row, landing, 1.5):
                    standing = self._rolling(p, 0.0)
                    if standing is None or standing['enter'] > 2.1:
                        self.pending = step + 2
                        self.climb = None
                        return 0
                return self._start_jump(p, row, running, step, 'bomb')
            return self._dodge(p, row, threat['bomb']['x'], step, direction)
        if at_ladder and walking_threat is not None:
            escape = (walking_threat['bomb']['h'] + 3.0) / max(0.8, self.climb_speed)
            if walking_threat['enter'] < min(8.0, escape) + 0.7:
                return 0
        return None

    def _basic(self, objects):
        players = [o for o in objects if o['category'] == 'Player']
        if not players:
            return 0
        p = self._box(players[0])
        for o in objects:
            if o['category'] in ('Bomb', 'MagicBomb'):
                b = self._box(o)
                if abs(b['f'] - p['f']) < 11.0 and abs(b['x'] - p['x']) < 22.0:
                    return 1
        ladders = [o for o in objects if o['category'] == 'Ladder'
                   and o['y'] < p['f'] - 5.0
                   and abs(o['y'] + o['height'] - p['f']) < 18.0]
        if ladders:
            o = min(ladders, key=lambda z: abs(z['x'] + z['width'] / 2.0 - p['x'])
                    + 2.0 * abs(z['y'] + z['height'] - p['f']))
            delta = o['x'] + o['width'] / 2.0 - p['x']
            if abs(delta) <= 3.0:
                return 2
            return 3 if delta > 0 else 4
        return 2

    def _act(self, observation):
        step = int(observation['episode_step'])
        if step < self.last_step:
            self.reset()
        dt = max(1, step - self.last_step) if self.last_step >= 0 else 1
        objects = observation['objects']
        platforms, ladders, bombs, players = [], [], [], []
        lives, bonus = None, None
        for o in objects:
            category = o['category']
            if category == 'Platform':
                platforms.append(o)
            elif category == 'Ladder':
                ladders.append(o)
            elif category in ('Bomb', 'MagicBomb'):
                bombs.append(o)
            elif category == 'Player':
                players.append(o)
            elif category == 'Princess':
                self.princess = self._box(o)
            elif category == 'Lives':
                lives = o['value']
            elif category == 'BonusPoints':
                bonus = o['value']
        self._build(platforms, ladders)
        new_life = lives is not None and self.last_lives is not None and lives < self.last_lives
        new_round = bonus is not None and self.last_bonus is not None and bonus > self.last_bonus + 100
        if lives is not None:
            self.last_lives = lives
        if bonus is not None:
            self.last_bonus = bonus
        if new_life or new_round:
            self._clear_motion()
            self.prev = None
            self.still = 0
        self._track(bombs, dt)
        if not players:
            self.missing += dt
            if self.missing >= 2:
                self._clear_motion()
            return self._finish(0, None, step)
        p = self._box(players[0])
        self.missing = 0
        if self.prev is not None:
            self.dx = (p['x'] - self.prev['x']) / dt
            self.dy = (p['f'] - self.prev['f']) / dt
            if abs(p['x'] - self.prev['x']) > max(24.0, self.speed * 4.0) or abs(p['f'] - self.prev['f']) > self.pitch * 0.9:
                self._clear_motion()
                self.dx = self.dy = 0.0
                self.still = 0
            if abs(self.dx) + abs(self.dy) < 0.25:
                self.still += dt
            else:
                self.still = 0
            if self.last_action in (3, 4) and abs(self.dx) < 0.3 and abs(self.dy) < 0.3:
                self.walk_stuck += dt
            else:
                self.walk_stuck = 0
        else:
            self.dx = self.dy = 0.0
            self.still = 0
            self.walk_stuck = 0
        self.flat_ticks = self.flat_ticks + dt if abs(self.dy) < 0.35 else 0
        if not self.rows:
            return self._finish(self._basic(objects), p, step)
        if self.jump is None and self.climb is None:
            expected_sign = 1 if self.last_action == 3 else -1
            if (self.last_ground and self.last_action in (3, 4)
                    and abs(self.dy) < 0.4 and 0.6 <= abs(self.dx) <= 12.0
                    and self._sign(self.dx) == expected_sign):
                self.walk_samples.append(abs(self.dx))
                self.walk_samples = self.walk_samples[-15:]
                self.speed = max(1.0, min(12.0, self._median(self.walk_samples)))
            if self.flat_ticks >= 2 and self.last_action in (0, 3, 4):
                r = self._nearest(p['f'])
                diff = p['f'] - self.rows[r]['y']
                if (abs(diff) <= self.pitch * 0.46 and self._supported(r, p['x'], 0.0)
                        and (not self.offset_samples or abs(diff - self.offset) <= 3.5)):
                    self.offset_samples.append(diff)
                    self.offset_samples = self.offset_samples[-11:]
                    self.offset = self._median(self.offset_samples)
        if self.climb is not None and self.last_action == 2 and -10.0 <= self.dy < -0.5:
            self.climb_speed = max(0.8, min(10.0, 0.7 * self.climb_speed + 0.3 * abs(self.dy)))
        if self.jump is not None:
            action = self._jump_action(p, step)
            if action is not None:
                return self._finish(action, p, step)
        if self.climb is not None and self.climb['moving']:
            action = self._climb_action(p, step)
            if action is not None:
                return self._finish(action, p, step)
        row = self._nearest(p['f'])
        base = self.rows[row]['y'] + self.offset
        grounded = abs(p['f'] - base) <= max(3.5, min(5.0, self.pitch * 0.2)) and abs(self.dy) <= 1.3
        if self.recovery > 0:
            self.recovery -= 1
            return self._finish(5, p, step)
        if self.pending is not None:
            until = self.pending
            self.pending = None
            if step <= until and grounded and self._can_jump(row, step):
                return self._finish(self._start_jump(p, row, 0, step, 'bomb'), p, step)
        if self.climb is not None:
            if self.climb['edge']['l'] != row and grounded:
                self.climb = None
                self.goal = None
            else:
                c = self.climb
                direction = self._sign(c['target'] - p['x']) if c['phase'] == 'adjust' else 0
                action = self._defend(p, row, direction, step, at_ladder=True)
                if action is not None:
                    return self._finish(action, p, step, action in (0, 3, 4) and grounded)
                action = self._climb_action(p, step)
                if action is not None:
                    return self._finish(action, p, step, action in (3, 4) and grounded)
                row = self._nearest(p['f'])
                base = self.rows[row]['y'] + self.offset
                grounded = abs(p['f'] - base) <= 5.0 and abs(self.dy) <= 1.3
        if not grounded:
            for e in self.all_edges:
                if (e['upper'] + self.offset + 4.0 < p['f'] < e['lower'] + self.offset - 4.0
                        and abs(p['x'] - self._aim(e)) <= max(4.0, e['w'] / 2.0 + 2.0)):
                    return self._finish(self._begin_climb(p, e, step, moving=True), p, step)
            if abs(p['f'] - base) > 5.0 or abs(self.dy) > 1.3:
                if self.last_action == 2 and self.dy < 0.0:
                    action = 2
                elif self.last_action in (3, 4):
                    action = self.last_action
                else:
                    action = 0
                return self._finish(action, p, step)
        if self.avoid is not None:
            direction, until = self.avoid
            if step < until and self._can_walk(row, p, direction):
                return self._finish(3 if direction > 0 else 4, p, step, True)
            self.avoid = None
        target, edge = self._choose_goal(row, p['x'], step)
        tolerance = max(1.6, min(4.0, self.speed * 0.55))
        delta = target - p['x']
        direction = self._sign(delta) if abs(delta) > tolerance else 0
        backing = False
        if self.runup is not None:
            if self.runup['row'] != row:
                self.runup = None
            else:
                back_delta = self.runup['x'] - p['x']
                if abs(back_delta) <= tolerance:
                    self.runup = None
                else:
                    direction = self._sign(back_delta)
                    backing = True
        falling = self._falling(p, direction * self.speed)
        if falling is not None:
            action = self._dodge(p, row, falling['x'], step, direction)
            if action is not None:
                return self._finish(action, p, step, True)
        gap = None
        if direction and not backing:
            gaps = self._gaps(row, p['x'], target)
            if gaps:
                gap = min(gaps, key=lambda z: z[0]) if direction > 0 else max(gaps, key=lambda z: z[1])
        if gap is not None and self._can_jump(row, step):
            a, b = gap
            distance = a - p['x'] if direction > 0 else p['x'] - b
            reach = self._reach() * 0.9
            launch = max(2.0, min(9.0, (reach - (b - a)) * 0.45))
            threshold = max(self.speed + 0.5, launch)
            if distance <= threshold:
                running = self._running()
                if running == direction:
                    far = b if direction > 0 else a
                    action = self._start_jump(p, row, direction, step, 'gap', far)
                    return self._finish(action, p, step)
                backx = p['x'] - direction * (self.speed * 2.5 + 2.0)
                for left, right in self.rows[row]['spans']:
                    if left - 1.0 <= p['x'] <= right + 1.0:
                        backx = max(left + 2.0, min(right - 2.0, backx))
                        break
                backdir = self._sign(backx - p['x'])
                if backdir and self._can_walk(row, p, backdir):
                    self.runup = {'row': row, 'x': backx}
                    return self._finish(3 if backdir > 0 else 4, p, step, True)
                return self._finish(self._start_jump(p, row, running, step, 'gap', b if direction > 0 else a), p, step)
        action = self._defend(p, row, direction, step, at_ladder=(direction == 0 and edge is not None))
        if action is not None:
            return self._finish(action, p, step, action in (0, 3, 4))
        if direction == 0 and edge is not None:
            return self._finish(self._begin_climb(p, edge, step), p, step)
        if direction:
            if self.walk_stuck >= 3:
                nearby = [e for e in self.all_edges
                          if abs(p['x'] - self._aim(e)) <= 7.0
                          and e['upper'] + self.offset - 5.0 <= p['f'] <= e['lower'] + self.offset + 5.0]
                if nearby:
                    e = min(nearby, key=lambda z: abs(z['lower'] + self.offset - p['f']))
                    return self._finish(self._begin_climb(p, e, step), p, step)
                if self.still >= 10 and self._can_jump(row, step):
                    return self._finish(self._start_jump(p, row, 0, step, 'unstick'), p, step)
            if self._can_walk(row, p, direction):
                return self._finish(3 if direction > 0 else 4, p, step, True)
            if self._can_jump(row, step) and self._running() == direction:
                return self._finish(self._start_jump(p, row, direction, step, 'gap'), p, step)
            self.goal = None
            return self._finish(2, p, step, True)
        if edge is None and self.still > 16:
            shift = (-4.0, 4.0, 0.0)[(step // 12) % 3]
            desired = self._goal_x(row) + shift
            d = self._sign(desired - p['x'])
            if abs(desired - p['x']) > tolerance and self._can_walk(row, p, d):
                return self._finish(3 if d > 0 else 4, p, step, True)
        return self._finish(2, p, step, True)

    def act(self, observation):
        try:
            return int(self._act(observation))
        except Exception:
            self._clear_motion()
            self.prev = None
            self.last_step = int(observation.get('episode_step', 0))
            action = self._basic(observation.get('objects', []))
            self.last_action = int(action)
            return int(action)
