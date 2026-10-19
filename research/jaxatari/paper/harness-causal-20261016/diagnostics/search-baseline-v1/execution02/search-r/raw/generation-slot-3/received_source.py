class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.geometry = None
        self.rows = []
        self.up = []
        self.edges = []
        self.pitch = 24.0
        self.offset = 0.0
        self.offset_samples = []
        self.feet = {}
        self.bias = {}
        self.failures = {}
        self.blocked = {}
        self.gap_failures = {}
        self.gap_shift = {}
        self.nojump = {}
        self.speed = 4.0
        self.walk_samples = []
        self.climb_speed = 2.0
        self.jump_time = 7.0
        self.jump_height = 16.0
        self.jump_speed = 4.0
        self.jump_range = 0.0
        self.durations = []
        self.heights = []
        self.ranges = []
        self.profile = {}
        self.jump_count = 0
        self.probed = False
        self.bombs = []
        self.flow = {}
        self.bomb_speed = 3.0
        self.princess = None
        self.last_step = -1
        self.last_action = 0
        self.prev = None
        self.last_ground = False
        self.dx = 0.0
        self.dy = 0.0
        self.flat = 0
        self.still = 0
        self.walk_stuck = 0
        self.missing = 0
        self.last_lives = None
        self.last_bonus = None
        self.last_score = None
        self.gain = 0
        self.protect = 0
        self.floor_ref = None
        self.floor_since = 0
        self.phase_used = set()
        self._clear()

    def _clear(self):
        self.jump = None
        self.climb = None
        self.goal = None
        self.runup = None
        self.pending = None
        self.phase = None

    @staticmethod
    def _sign(x):
        return 1 if x > 0 else (-1 if x < 0 else 0)

    @staticmethod
    def _median(values):
        values = sorted(values)
        return values[len(values) // 2]

    @staticmethod
    def _box(o):
        w, h = float(o['width']), float(o['height'])
        return {'x': o['x'] + w * 0.5, 'y': float(o['y']),
                'f': o['y'] + h, 'w': w, 'h': h}

    def _finish(self, action, p, step, ground=False):
        self.prev = p
        self.last_step = step
        self.last_action = int(action)
        self.last_ground = ground
        return int(action)

    def _key(self, row):
        return round(self.rows[row]['y'], 1)

    def _base(self, row):
        return self.feet.get(self._key(row), self.rows[row]['y'] + self.offset)

    def _floor(self, foot):
        return min(range(len(self.rows)), key=lambda i: abs(foot - self._base(i)))

    def _supported(self, row, x, margin=1.0):
        return any(a + margin <= x <= b - margin for a, b in self.rows[row]['spans'])

    def _gaps(self, row, a, b):
        lo, hi = min(a, b), max(a, b)
        return [(x, y) for x, y in self.rows[row]['gaps']
                if x < hi - 0.1 and y > lo + 0.1]

    def _walkable(self, row, p, direction):
        x = p['x'] + direction * self.speed
        return self._supported(row, x, 1.0) and not self._gaps(row, p['x'], x)

    def _reach(self):
        if self.jump_range > 0:
            return self.jump_range
        return max(12.0, self.speed * self.jump_time)

    def _build(self, platforms, ladders):
        pp = tuple(sorted(set((o['x'], o['y'], o['width'], o['height'])
                              for o in platforms if o['width'] > 0 and o['height'] > 0)))
        ll = tuple(sorted(set((o['x'], o['y'], o['width'], o['height'])
                              for o in ladders if o['width'] > 0 and o['height'] > 0)))
        key = (pp, ll)
        if not pp or key == self.geometry:
            return
        if self.geometry is not None:
            self._clear()
            self.floor_ref = None
        groups = []
        for x, y, w, h in sorted(pp, key=lambda z: (z[1], z[0])):
            if groups and abs(y - groups[-1]['y']) <= 3.0:
                g = groups[-1]
                g['sum'] += float(y * w)
                g['weight'] += w
                g['y'] = g['sum'] / g['weight']
                g['spans'].append((float(x), float(x + w)))
            else:
                groups.append({'y': float(y), 'sum': float(y * w),
                               'weight': w, 'spans': [(float(x), float(x + w))]})
        self.rows = []
        for g in groups:
            spans = []
            for a, b in sorted(g['spans']):
                if spans and a <= spans[-1][1] + 0.5:
                    spans[-1][1] = max(spans[-1][1], b)
                else:
                    spans.append([a, b])
            gaps = [(spans[i][1], spans[i + 1][0]) for i in range(len(spans) - 1)
                    if spans[i + 1][0] - spans[i][1] > 1.0]
            self.rows.append({'y': g['y'], 'spans': spans, 'gaps': gaps})
        if len(self.rows) > 1:
            self.pitch = self._median([self.rows[i + 1]['y'] - self.rows[i]['y']
                                       for i in range(len(self.rows) - 1)])
        self.up = [[] for unused in self.rows]
        self.edges = []
        seen = set()
        for x, y, w, h in ll:
            if len(self.rows) < 2:
                break
            bottom = y + h
            first = min(range(len(self.rows)), key=lambda i: abs(self.rows[i]['y'] - y))
            last = min(range(len(self.rows)), key=lambda i: abs(self.rows[i]['y'] - bottom))
            if last > first and h > 0.65 * (self.rows[last]['y'] - self.rows[first]['y']):
                pairs = list(range(first, last))
            else:
                pairs = [min(range(len(self.rows) - 1),
                             key=lambda i: abs(y - self.rows[i]['y'])
                             + abs(bottom - self.rows[i + 1]['y'])
                             + 0.4 * abs(y + bottom - self.rows[i]['y'] - self.rows[i + 1]['y']))]
            for i in pairs:
                xc = x + w * 0.5
                ek = (round(xc, 1), self._key(i), self._key(i + 1))
                if ek in seen:
                    continue
                seen.add(ek)
                e = {'x': float(xc), 'w': float(w), 'u': i, 'l': i + 1, 'key': ek}
                self.up[i + 1].append(e)
                self.edges.append(e)
        self.geometry = key

    def _aim(self, e):
        return e['x'] + self.bias.get(e['key'], 0.0)

    def _camp(self, row, x):
        spans = self.rows[row]['spans']
        containing = [(a, b) for a, b in spans if a - 1.0 <= x <= b + 1.0]
        a, b = max(containing or spans, key=lambda z: z[1] - z[0])
        center = (a + b) * 0.5
        if b - a > 50:
            return max(center - 10.0, min(center + 10.0, x))
        return center

    def _destination(self, row):
        x = self.princess['x'] if self.princess else 120.0
        choices = [max(a + min(3.0, (b - a) * 0.25),
                       min(b - min(3.0, (b - a) * 0.25), x))
                   for a, b in self.rows[row]['spans']]
        return min(choices, key=lambda z: abs(z - x))

    def _gap_key(self, row, gap, direction):
        return (self._key(row), round(gap[0], 1), round(gap[1], 1), direction)

    def _travel(self, row, a, b):
        cost = abs(a - b) / max(1.0, self.speed)
        direction = self._sign(b - a)
        for gap in self._gaps(row, a, b):
            width = gap[1] - gap[0]
            cost += 32.0 + width * 0.25
            if width + 5.0 > self._reach():
                cost += 100.0
            cost += self.gap_failures.get(self._gap_key(row, gap, direction), 0) * 30.0
        return cost

    def _choose(self, row, x, step):
        if row == 0:
            target = self._destination(row)
            age = step - self.floor_since
            if age > 28:
                shift = (10.0, -10.0, 0.0)[((age - 28) // 18) % 3]
                if self._supported(row, target + shift, 2.0):
                    target += shift
            return target, None
        if self.goal is not None:
            e = self.goal['edge']
            if (self.goal['row'] != row or step - self.goal['start'] > 120
                    or self.blocked.get(e['key'], -1) > step):
                self.goal = None
        if self.goal is None:
            memo = {}
            def solve(r, pos):
                mk = (r, round(pos, 1))
                if mk in memo:
                    return memo[mk]
                destination = self._destination(r) if r == 0 else self._camp(r, pos)
                best = (r, self._travel(r, pos, destination), None)
                for e in self.up[r]:
                    if self.blocked.get(e['key'], -1) > step:
                        continue
                    top, tail, ignored = solve(e['u'], self._aim(e))
                    cost = self._travel(r, pos, self._aim(e)) + tail
                    cost += (self.rows[r]['y'] - self.rows[e['u']]['y']) / max(1.0, self.climb_speed)
                    cost += 3.0 + min(100.0, self.failures.get(e['key'], 0) * 18.0)
                    if (top, cost) < best[:2]:
                        best = (top, cost, e)
                memo[mk] = best
                return best
            top, cost, e = solve(row, x)
            if e is None:
                return self._camp(row, x), None
            self.goal = {'row': row, 'edge': e, 'start': step}
        e = self.goal['edge']
        return self._aim(e), e

    def _track(self, objects, dt):
        current = []
        for o in objects:
            b = self._box(o)
            b['cat'] = o['category']
            current.append(b)
        pairs = []
        for i, b in enumerate(current):
            for j, old in enumerate(self.bombs):
                if b['cat'] != old['cat']:
                    continue
                if abs(b['x'] - old['x']) > 18.0 * dt or abs(b['y'] - old['y']) > 30.0 * dt:
                    continue
                error = abs(b['x'] - old['x'] - old['vx'] * dt)
                error += abs(b['y'] - old['y'] - old['vy'] * dt) * 0.9
                pairs.append((error, i, j))
        matches, used = {}, set()
        for error, i, j in sorted(pairs):
            if i not in matches and j not in used:
                matches[i] = j
                used.add(j)
        result = []
        for i, b in enumerate(current):
            b.update(vx=0.0, vy=0.0, age=1)
            if i in matches:
                old = self.bombs[matches[i]]
                vx = (b['x'] - old['x']) / dt
                vy = (b['y'] - old['y']) / dt
                b['age'] = old['age'] + 1
                b['vx'] = vx if old['age'] < 2 or vx * old['vx'] <= 0 else 0.85 * vx + 0.15 * old['vx']
                b['vy'] = vy if abs(vy - old['vy']) > 3.0 else 0.85 * vy + 0.15 * old['vy']
            if self.rows:
                r = min(range(len(self.rows)), key=lambda k: abs(b['f'] - self.rows[k]['y']))
                fk = self._key(r)
                if abs(b['f'] - self.rows[r]['y']) < 12.0:
                    if b['age'] == 1:
                        b['vx'] = self.flow.get(fk, 0.0)
                    elif abs(b['vy']) < 1.5 and abs(b['vx']) > 0.5:
                        self.flow[fk] = b['vx']
                        self.bomb_speed = 0.9 * self.bomb_speed + 0.1 * abs(b['vx'])
            result.append(b)
        self.bombs = result

    def _lift(self, t):
        if t <= 0.0 or t >= self.jump_time:
            return 0.0
        k = int(t)
        fraction = t - k
        def value(a):
            if a <= 0 or a >= self.jump_time:
                return 0.0
            if a in self.profile:
                return self._median(self.profile[a])
            z = a / self.jump_time
            return 4.0 * self.jump_height * z * (1.0 - z)
        return value(k) * (1.0 - fraction) + value(k + 1) * fraction

    def _risk(self, p, vx=0.0, vy=0.0, horizon=2.0, jumping=False, top=None):
        if not self.bombs:
            return 0.0
        risk = 0.0
        n = max(1, int(horizon * 4.0))
        for b in self.bombs:
            if abs(b['x'] - p['x']) > 110.0 or abs(b['y'] - p['y']) > 100.0:
                continue
            radius = max(3.0, (p['w'] + b['w']) * 0.5 - 0.5)
            for i in range(1, n + 1):
                t = i * horizon / n
                px = p['x'] + vx * t
                foot = p['f'] - self._lift(t) if jumping else p['f'] + vy * t
                if top is not None:
                    foot = max(top, foot)
                bx = b['x'] + b['vx'] * t
                by = b['y'] + b['vy'] * t
                dx = abs(bx - px)
                if dx < radius and by + b['h'] - 1.0 > foot - p['h'] + 2.0 and by + 1.0 < foot - 0.5:
                    risk += (2.0 - t / horizon) * (2.0 - dx / radius) * 4.0
        return risk

    def _rolling(self, p, vx):
        best = None
        for b in self.bombs:
            if b['f'] - p['f'] > 6.0 or b['f'] - p['f'] < -13.0:
                continue
            if b['y'] > p['f'] + 1.0 or abs(b['vy']) > 2.5:
                continue
            dx = b['x'] - p['x']
            bv = b['vx']
            if b['age'] == 1 and abs(bv) < 0.2:
                bv = -self._sign(dx) * max(2.0, self.bomb_speed)
            rv = bv - vx
            radius = (p['w'] + b['w']) * 0.5 + 0.5
            if abs(dx) <= radius:
                enter, center = 0.0, 0.0
            elif dx * rv < 0 and abs(rv) > 0.15:
                center = -dx / rv
                enter = max(0.0, (abs(dx) - radius) / abs(rv))
            else:
                continue
            if center > 10.0:
                continue
            threat = {'b': b, 'enter': enter, 'center': center, 'vx': bv}
            if best is None or enter < best['enter']:
                best = threat
        return best

    def _running(self):
        if self.last_action == 3 and self.dx > 0.3:
            return 1
        if self.last_action == 4 and self.dx < -0.3:
            return -1
        return 0

    def _can_jump(self, row, step):
        return row > 0 and step >= self.nojump.get(self._key(row), -1)

    def _dodge(self, p, row, preferred=0, horizon=2.0):
        choices = [(self._risk(p, horizon=horizon) + 0.5, 0)]
        for d in (-1, 1):
            if self._walkable(row, p, d):
                score = self._risk(p, d * self.speed, horizon=horizon)
                if not self._supported(row, p['x'] + d * self.speed * 2.0, 1.0):
                    score += 15.0
                if d == preferred:
                    score -= 1.5
                choices.append((score, 3 if d > 0 else 4))
        return min(choices)[1]

    def _start_jump(self, p, row, direction, step, reason, gap=None, target=None):
        self.jump = {'start': step, 'x': p['x'], 'base': p['f'], 'row': row,
                     'floor': self._key(row), 'dir': direction, 'reason': reason,
                     'gap': gap, 'target': target, 'air': False, 'minimum': p['f'],
                     'samples': {}, 'velocities': [], 'braked': False, 'magic': False}
        self.climb = None
        self.runup = None
        self.pending = None
        return 1

    def _jump_action(self, p, step):
        j = self.jump
        age = step - j['start']
        lift = j['base'] - p['f']
        j['minimum'] = min(j['minimum'], p['f'])
        if 0 < age <= 20:
            j['samples'][age] = max(0.0, lift)
        if lift > 1.5:
            j['air'] = True
        if self.gain in (125, 150, 175):
            j['magic'] = True
        if j['dir'] and 0.5 < abs(self.dx) < 14.0 and self._sign(self.dx) == j['dir']:
            j['velocities'].append(abs(self.dx))
        row = self._floor(p['f'])
        same = abs(p['f'] - j['base']) <= 2.5 and self.dy >= -0.25
        other = (p['f'] < j['base'] - self.pitch * 0.55
                 and abs(p['f'] - self._base(row)) < 5.0 and self.flat >= 1)
        if j['air'] and age >= 3 and (same or (other and (j['magic'] or age > self.jump_time + 2))):
            if same and not j['magic'] and j['base'] - j['minimum'] >= 5.0:
                self.durations.append(max(3.0, min(16.0, float(age))))
                self.heights.append(max(6.0, min(36.0, j['base'] - j['minimum'])))
                self.durations = self.durations[-7:]
                self.heights = self.heights[-7:]
                self.jump_time = self._median(self.durations)
                self.jump_height = self._median(self.heights)
                for a, value in j['samples'].items():
                    if a <= self.jump_time:
                        values = self.profile.setdefault(a, [])
                        values.append(value)
                        self.profile[a] = values[-5:]
                if j['dir'] and not j['braked']:
                    distance = abs(p['x'] - j['x']) - self.speed * 0.25
                    if 7.0 < distance < 85.0:
                        self.ranges.append(distance)
                        self.ranges = self.ranges[-7:]
                        self.jump_range = self._median(self.ranges)
                    if j['velocities']:
                        self.jump_speed = self._median(j['velocities'])
                self.jump_count += 1
            self.jump = None
            if other:
                self.goal = None
                self.floor_ref = None
            return None
        if not j['air'] and age >= 3:
            self.nojump[j['floor']] = step + 24
            self.jump = None
            return None
        if p['f'] > j['base'] + 7.0 or age > max(20.0, self.jump_time * 2.5):
            if j['gap'] is not None:
                key = self._gap_key(j['row'], j['gap'], j['dir'])
                self.gap_failures[key] = self.gap_failures.get(key, 0) + 1
                self.gap_shift[key] = max(-3.0, self.gap_shift.get(key, 0.0) - 1.5)
            self.jump = None
            self.goal = None
            return 0
        d = j['dir']
        if not d:
            return 0
        brake = False
        spans = self.rows[row]['spans']
        nextx = p['x'] + d * self.speed
        if nextx < spans[0][0] + 2.0 or nextx > spans[-1][1] - 2.0:
            brake = True
        if j['gap'] is not None:
            far = j['gap'][1] if d > 0 else j['gap'][0]
            if d * (p['x'] - far) > 4.0:
                brake = True
        elif j['target'] is not None and d * (p['x'] - j['target']) > 2.0:
            if self._supported(row, p['x'], 3.0):
                brake = True
        if j['magic'] and other:
            brake = True
        if brake:
            j['braked'] = True
            return 0
        return 3 if d > 0 else 4

    def _defend(self, p, row, direction, step, at_ladder=False, target=None):
        run = self._running()
        jv = run * (self.jump_speed if self.jump_count else self.speed)
        rolling = self._rolling(p, jv)
        walking = self._rolling(p, direction * self.speed)
        threat = rolling if rolling is not None else walking
        peak = self.jump_time * 0.5
        ready = rolling is not None and (rolling['center'] <= peak + 0.65 or rolling['enter'] <= 1.15)
        if walking is not None and walking['enter'] <= 1.0:
            ready = True
        falling = any(b['vy'] > 1.2 and b['f'] < p['f'] + 2.0
                      and b['f'] + b['vy'] * 2.5 > p['y']
                      and abs(b['x'] - p['x']) < 25.0 for b in self.bombs)
        imminent = self._risk(p, direction * self.speed, horizon=2.25 if falling else 1.25)
        if falling and imminent > 14.0:
            return self._dodge(p, row, direction, 2.25)
        if ready and threat is not None:
            if self._can_jump(row, step):
                landing = p['x'] + run * self._reach()
                good_landing = self._supported(row, landing, 1.5)
                jump_risk = self._risk(p, jv, horizon=min(10.0, self.jump_time), jumping=True)
                if run and (not good_landing or jump_risk > 85.0):
                    standing = self._rolling(p, 0.0)
                    if ((standing is None or standing['enter'] > 1.5)
                            and self._risk(p, horizon=1.5) < 12.0):
                        self.pending = step + 2
                        self.climb = None
                        return 0
                if good_landing and (jump_risk < 85.0 or imminent > 25.0):
                    return self._start_jump(p, row, run, step, 'bomb', target=target)
                if imminent > 12.0 or threat['enter'] < 1.2:
                    return self._dodge(p, row, direction)
            else:
                return self._dodge(p, row, direction)
        if at_ladder:
            up_risk = self._risk(p, vy=-self.climb_speed, horizon=3.5)
            wait_risk = self._risk(p, horizon=3.5)
            if up_risk > 22.0 and wait_risk + 12.0 < up_risk:
                return 0
        if imminent > 18.0:
            return self._dodge(p, row, direction, 2.0)
        return None

    def _begin_climb(self, p, e, step, moving=False):
        self.climb = {'edge': e, 'start': step, 'try_start': step, 'base': p['f'],
                      'moving': moving, 'idle': 0, 'phase': 'try',
                      'tried': [], 'target': p['x'], 'wait': 0}
        self.runup = None
        return 2

    def _climb_action(self, p, step):
        c = self.climb
        e = c['edge']
        progress = c['base'] - p['f']
        if not c['moving'] and progress > 0.75:
            c['moving'] = True
            self.bias[e['key']] = max(-9.0, min(9.0, p['x'] - e['x']))
            self.feet[self._key(e['l'])] = c['base']
            self.failures[e['key']] = 0
            self.blocked[e['key']] = -1
        if c['moving']:
            target = self._base(e['u'])
            if self.last_action == 2 and abs(self.dy) < 0.35:
                c['idle'] += 1
            elif abs(self.dy) > 0.35:
                c['idle'] = 0
            if p['f'] < target - 5.0 or (c['idle'] >= 2 and p['f'] <= target + 6.0):
                r = self._floor(p['f'])
                if abs(p['f'] - self._base(r)) < 9.0:
                    self.feet[self._key(r)] = p['f']
                self.climb = None
                self.goal = None
                self.floor_ref = None
                return None
            if c['idle'] >= 5 and progress > self.pitch * 0.45:
                r = self._floor(p['f'])
                self.feet[self._key(r)] = p['f']
                self.climb = None
                self.goal = None
                return None
            if c['idle'] >= 7 or step - c['start'] > 90:
                self.climb = None
                self.goal = None
                self.blocked[e['key']] = step + 50
                return 5
            up = self._risk(p, vy=-self.climb_speed, horizon=3.0, top=target)
            if up > 20.0:
                wait = self._risk(p, horizon=3.0)
                down = self._risk(p, vy=self.climb_speed, horizon=2.0)
                if wait + 12.0 < up and c['wait'] < 12:
                    c['wait'] += 1
                    return 0
                if down + 20.0 < up and p['f'] < c['base'] - 4.0:
                    c['wait'] = 0
                    return 5
            c['wait'] = 0
            return 2
        if c['phase'] == 'adjust':
            delta = c['target'] - p['x']
            if abs(delta) > max(1.2, self.speed * 0.52):
                d = self._sign(delta)
                if self._walkable(e['l'], p, d) and self.walk_stuck < 3:
                    return 3 if d > 0 else 4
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
        radius = max(7.0, (e['w'] + p['w']) * 0.5 + 2.0)
        candidates = []
        for k in range(-3, 4):
            x = p['x'] + k * self.speed
            if abs(x - ideal) > radius or not self._supported(e['l'], x, 1.0):
                continue
            if any(abs(x - old) < max(1.0, self.speed * 0.65) for old in c['tried']):
                continue
            candidates.append(x)
        if not candidates or len(c['tried']) >= 6:
            n = self.failures.get(e['key'], 0) + 1
            self.failures[e['key']] = n
            self.blocked[e['key']] = step + min(160, 35 * n)
            if e['key'] not in self.phase_used:
                options = []
                for a, b in self.rows[e['l']]['spans']:
                    if a + 1 <= p['x'] <= b - 1:
                        if a <= 1:
                            options.append((p['x'] - a, -1))
                        if b >= 159:
                            options.append((b - p['x'], 1))
                if options:
                    self.phase_used.add(e['key'])
                    self.phase = {'row': e['l'], 'dir': min(options)[1],
                                  'start': step, 'key': e['key']}
            self.climb = None
            self.goal = None
            return None
        c['target'] = min(candidates, key=lambda x: abs(x - ideal))
        c['phase'] = 'adjust'
        return 3 if c['target'] > p['x'] else 4

    def _basic(self, objects):
        players = [o for o in objects if o['category'] == 'Player']
        if not players:
            return 0
        p = self._box(players[0])
        for o in objects:
            if o['category'] in ('Bomb', 'MagicBomb'):
                b = self._box(o)
                if abs(b['f'] - p['f']) < 10 and abs(b['x'] - p['x']) < 20:
                    return 1
        ladders = [o for o in objects if o['category'] == 'Ladder'
                   and o['y'] < p['f'] - 5 and abs(o['y'] + o['height'] - p['f']) < 20]
        if not ladders:
            return 2
        l = min(ladders, key=lambda o: abs(o['x'] + o['width'] * 0.5 - p['x'])
                + abs(o['y'] + o['height'] - p['f']) * 2)
        delta = l['x'] + l['width'] * 0.5 - p['x']
        return 2 if abs(delta) <= 2.5 else (3 if delta > 0 else 4)

    def _act(self, observation):
        step = int(observation['episode_step'])
        if step < self.last_step:
            self.reset()
        dt = max(1, step - self.last_step) if self.last_step >= 0 else 1
        objects = observation['objects']
        platforms, ladders, bombs, players = [], [], [], []
        lives, bonus, score = None, None, None
        for o in objects:
            cat = o['category']
            if cat == 'Platform':
                platforms.append(o)
            elif cat == 'Ladder':
                ladders.append(o)
            elif cat in ('Bomb', 'MagicBomb'):
                bombs.append(o)
            elif cat == 'Player':
                players.append(o)
            elif cat == 'Princess':
                self.princess = self._box(o)
            elif cat == 'Lives':
                lives = o['value']
            elif cat == 'BonusPoints':
                bonus = o['value']
            elif cat == 'PlayerScore':
                score = o['value']
        self._build(platforms, ladders)
        new_life = lives is not None and self.last_lives is not None and lives < self.last_lives
        new_round = bonus is not None and self.last_bonus is not None and bonus > self.last_bonus + 100
        self.gain = 0 if score is None or self.last_score is None else (score - self.last_score) % 10000
        if self.gain > 2000:
            self.gain = 0
        if lives is not None:
            self.last_lives = lives
        if bonus is not None:
            self.last_bonus = bonus
        if score is not None:
            self.last_score = score
        if new_life or new_round:
            self._clear()
            self.prev = None
            self.flat = 0
            self.floor_ref = None
            self.protect = step + 5
        self._track(bombs, dt)
        if not players:
            self.missing += dt
            if self.missing >= 2:
                self._clear()
                self.floor_ref = None
            return self._finish(0, None, step)
        p = self._box(players[0])
        if self.missing >= 2:
            self.protect = max(self.protect, step + 3)
        self.missing = 0
        if self.prev is not None:
            self.dx = (p['x'] - self.prev['x']) / dt
            self.dy = (p['f'] - self.prev['f']) / dt
            if abs(p['x'] - self.prev['x']) > 45 or p['f'] - self.prev['f'] > self.pitch * 1.3:
                self._clear()
                self.floor_ref = None
                self.dx = self.dy = 0.0
                self.flat = 0
            elif self.prev['f'] - p['f'] > self.pitch * 0.8:
                self.climb = None
                self.goal = None
                self.runup = None
                self.floor_ref = None
                if self.jump is not None:
                    self.jump['magic'] = True
            self.still = self.still + dt if abs(self.dx) + abs(self.dy) < 0.3 else 0
            self.walk_stuck = self.walk_stuck + dt if self.last_action in (3, 4) and abs(self.dx) + abs(self.dy) < 0.3 else 0
        else:
            self.dx = self.dy = 0.0
            self.still = self.walk_stuck = 0
        self.flat = self.flat + dt if abs(self.dy) < 0.35 else 0
        if not self.rows:
            return self._finish(self._basic(objects), p, step)
        if self.jump is None and (self.climb is None or not self.climb['moving']):
            if (self.last_ground and self.last_action in (3, 4) and abs(self.dy) < 0.4
                    and 0.6 <= abs(self.dx) <= 12.0
                    and self._sign(self.dx) == (1 if self.last_action == 3 else -1)):
                self.walk_samples.append(abs(self.dx))
                self.walk_samples = self.walk_samples[-15:]
                self.speed = self._median(self.walk_samples)
            if self.flat >= 2 and self.last_action in (0, 3, 4):
                r = self._floor(p['f'])
                diff = p['f'] - self.rows[r]['y']
                if self._supported(r, p['x'], 0.0) and abs(diff - self.offset) < self.pitch * 0.65:
                    self.feet[self._key(r)] = p['f']
                    if not self.offset_samples or abs(diff - self.offset) < 4.0:
                        self.offset_samples.append(diff)
                        self.offset_samples = self.offset_samples[-11:]
                        self.offset = self._median(self.offset_samples)
        if self.climb is not None and self.last_action == 2 and -10.0 < self.dy < -0.4:
            self.climb_speed = max(0.8, 0.65 * self.climb_speed + 0.35 * abs(self.dy))
        if self.jump is not None:
            a = self._jump_action(p, step)
            if a is not None:
                return self._finish(a, p, step)
        if self.climb is not None and self.climb['moving']:
            a = self._climb_action(p, step)
            if a is not None:
                return self._finish(a, p, step)
        row = self._floor(p['f'])
        ground = abs(p['f'] - self._base(row)) <= 5.0 and abs(self.dy) <= 1.3
        if step < self.protect and self._risk(p, horizon=1.5) < 8:
            return self._finish(0, p, step, ground)
        if self.pending is not None:
            expiry = self.pending
            self.pending = None
            if step <= expiry and ground and self._can_jump(row, step):
                threat = self._rolling(p, 0.0)
                if threat is not None and threat['center'] < self.jump_time * 0.65:
                    return self._finish(self._start_jump(p, row, 0, step, 'bomb'), p, step)
        if self.climb is not None:
            c = self.climb
            if ground and c['edge']['l'] != row:
                self.climb = None
                self.goal = None
            else:
                d = self._sign(c['target'] - p['x']) if c['phase'] == 'adjust' else 0
                a = self._defend(p, row, d, step, at_ladder=True)
                if a is not None:
                    return self._finish(a, p, step, ground and a in (0, 3, 4))
                a = self._climb_action(p, step)
                if a is not None:
                    return self._finish(a, p, step, ground and a in (0, 3, 4))
        if not ground:
            if self.dy <= 0.4:
                nearby = [e for e in self.edges
                          if self._base(e['u']) + 4 < p['f'] < self._base(e['l']) - 4
                          and abs(p['x'] - self._aim(e)) < max(4.0, e['w'] * 0.5 + 2.0)]
                if nearby and (self.last_action == 2 or self.flat >= 3):
                    e = min(nearby, key=lambda e: abs(p['x'] - self._aim(e)))
                    return self._finish(self._begin_climb(p, e, step, True), p, step)
            if self.flat >= 3 and self._supported(row, p['x'], 0.0):
                self.feet[self._key(row)] = p['f']
                ground = True
            else:
                a = 2 if self.last_action == 2 and self.dy < 0 else 0
                return self._finish(a, p, step)
        if row != self.floor_ref:
            self.floor_ref = row
            self.floor_since = step
            self.goal = None
            self.runup = None
        if self.phase is not None:
            phase = self.phase
            d = phase['dir']
            if phase['row'] != row or step - phase['start'] > 48 or self.walk_stuck >= 2 or not self._walkable(row, p, d):
                self.blocked[phase['key']] = step - 1
                self.phase = None
                self.goal = None
            else:
                a = self._defend(p, row, d, step)
                if a is None:
                    a = 3 if d > 0 else 4
                return self._finish(a, p, step, a in (0, 3, 4))
        age = step - self.floor_since
        farming = row > 0 and age > 170 and age % 160 < 100
        if farming:
            target, edge = self._camp(row, p['x']), None
        else:
            target, edge = self._choose(row, p['x'], step)
        if row > 0 and self._can_jump(row, step) and self.runup is None:
            magic = [b for b in self.bombs if b['cat'] == 'MagicBomb'
                     and abs(b['f'] - p['f']) < 10.0 and abs(b['vy']) < 2.0
                     and max(22.0, self.speed * 4.0) < abs(b['x'] - p['x']) < 65.0]
            if magic:
                b = min(magic, key=lambda b: abs(b['x'] - p['x']))
                intercept = p['x'] + self._sign(b['x'] - p['x']) * min(24.0, abs(b['x'] - p['x']) * 0.45)
                if self._supported(row, intercept, 3.0) and not self._gaps(row, p['x'], intercept):
                    target, edge = intercept, None
        tolerance = max(1.4, min(3.0, self.speed * 0.5 + 0.2))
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
        gap = None
        if direction and not backing:
            gaps = self._gaps(row, p['x'], target)
            if gaps:
                gap = min(gaps, key=lambda g: g[0]) if direction > 0 else max(gaps, key=lambda g: g[1])
        if gap is not None:
            distance = gap[0] - p['x'] if direction > 0 else p['x'] - gap[1]
            gk = self._gap_key(row, gap, direction)
            launch = min(9.0, max(3.0, (self._reach() - gap[1] + gap[0]) * 0.44))
            threshold = max(self.speed + min(3.0, p['w'] * 0.3), launch)
            threshold += self.gap_shift.get(gk, 0.0)
            if distance <= threshold:
                if not self._can_jump(row, step):
                    if edge is not None:
                        self.blocked[edge['key']] = step + 30
                        self.goal = None
                    return self._finish(self._dodge(p, row, -direction), p, step, True)
                if self._running() == direction:
                    return self._finish(self._start_jump(p, row, direction, step, 'gap', gap), p, step)
                backx = p['x'] - direction * (self.speed * 2.0 + 1.0)
                for a, b in self.rows[row]['spans']:
                    if a - 1 <= p['x'] <= b + 1:
                        backx = max(a + 2.0, min(b - 2.0, backx))
                        break
                bd = self._sign(backx - p['x'])
                if bd and self._walkable(row, p, bd):
                    self.runup = {'row': row, 'x': backx}
                    return self._finish(3 if bd > 0 else 4, p, step, True)
                if self._walkable(row, p, direction):
                    return self._finish(3 if direction > 0 else 4, p, step, True)
                return self._finish(0, p, step, True)
        a = self._defend(p, row, direction, step, at_ladder=(direction == 0 and edge is not None), target=target)
        if a is not None:
            return self._finish(a, p, step, a in (0, 3, 4))
        if direction == 0 and edge is not None:
            return self._finish(self._begin_climb(p, edge, step), p, step)
        if direction:
            if self.walk_stuck >= 3:
                nearby = [e for e in self.up[row] if abs(p['x'] - self._aim(e)) < 8.0]
                if nearby:
                    e = min(nearby, key=lambda e: abs(p['x'] - self._aim(e)))
                    return self._finish(self._begin_climb(p, e, step), p, step)
                if self.still > 9 and self._can_jump(row, step):
                    return self._finish(self._start_jump(p, row, 0, step, 'unstick'), p, step)
            if (not self.probed and not self.jump_count and gap is not None
                    and self._running() == direction and self._can_jump(row, step)
                    and abs(gap[0] - p['x'] if direction > 0 else p['x'] - gap[1]) > self._reach() + 16.0):
                endpoint = p['x'] + direction * (self._reach() + 7.0)
                if (self._supported(row, endpoint, 4.0) and not self._gaps(row, p['x'], endpoint)
                        and self._risk(p, direction * self.speed, horizon=self.jump_time, jumping=True) < 1.0):
                    self.probed = True
                    return self._finish(self._start_jump(p, row, direction, step, 'probe'), p, step)
            if self._walkable(row, p, direction):
                return self._finish(3 if direction > 0 else 4, p, step, True)
            if edge is not None:
                self.blocked[edge['key']] = step + 35
                self.goal = None
            return self._finish(0, p, step, True)
        return self._finish(2 if row == 0 else 0, p, step, True)

    def act(self, observation):
        try:
            return int(self._act(observation))
        except Exception:
            self._clear()
            self.prev = None
            self.last_ground = False
            self.last_step = int(observation.get('episode_step', 0))
            action = self._basic(observation.get('objects', []))
            self.last_action = int(action)
            return int(action)
