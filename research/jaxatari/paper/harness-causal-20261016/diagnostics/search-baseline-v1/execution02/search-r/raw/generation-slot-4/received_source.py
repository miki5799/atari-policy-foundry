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
        self.offsets = []
        self.feet = {}
        self.foot_samples = {}
        self.bias = {}
        self.failures = {}
        self.blocked = {}
        self.gap_bad = {}
        self.wall_used = set()
        self.nojump = {}
        self.speed = 4.0
        self.walk_samples = []
        self.climb_speed = 2.0
        self.jump_time = 8.0
        self.jump_height = 18.0
        self.air_ratio = 1.0
        self.jump_range = 0.0
        self.durations = []
        self.heights = []
        self.ranges = []
        self.profile = {}
        self.calibrated = False
        self.probe_tried = False
        self.run_probe_tried = False
        self.timing = 0.0
        self.bombs = []
        self.flow = {}
        self.bomb_feet = {}
        self.bomb_speed = 3.0
        self.next_id = 0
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
        self.lost_step = None
        self.last_lives = None
        self.last_bonus = None
        self.last_score = None
        self.gain = 0
        self.floor_ref = None
        self.floor_since = 0
        self.event = None
        self.recovery = 0
        self._clear_motion()

    def _clear_motion(self):
        self.jump = None
        self.climb = None
        self.goal = None
        self.back = None
        self.phase = None
        self.recovery = 0
        self.last_ground = False

    @staticmethod
    def _sign(x):
        return 1 if x > 0 else (-1 if x < 0 else 0)

    @staticmethod
    def _median(a):
        b = sorted(a)
        return b[len(b) // 2]

    @staticmethod
    def _box(o):
        w, h = float(o['width']), float(o['height'])
        return {'x': float(o['x']) + w * 0.5, 'y': float(o['y']),
                'f': float(o['y']) + h, 'w': w, 'h': h}

    def _emit(self, action, p, step, ground=False):
        self.prev = p
        self.last_step = step
        self.last_action = int(action)
        self.last_ground = bool(ground)
        return int(action)

    def _key(self, r):
        return round(self.rows[r]['y'], 1)

    def _base(self, r):
        return self.feet.get(self._key(r), self.rows[r]['y'] + self.offset)

    def _row(self, foot):
        return min(range(len(self.rows)), key=lambda r: abs(foot - self._base(r)))

    def _solid(self, r, x, margin=1.0):
        return any(a + margin <= x <= b - margin for a, b in self.rows[r]['spans'])

    def _gaps(self, r, a, b):
        lo, hi = min(a, b), max(a, b)
        return [(x, y) for x, y in self.rows[r]['gaps']
                if x < hi - 0.05 and y > lo + 0.05]

    def _walkable(self, r, p, d):
        x = p['x'] + d * self.speed
        return self._solid(r, x, 0.7) and not self._gaps(r, p['x'], x)

    def _reach(self):
        if self.jump_range > 0.0:
            return self.jump_range
        return max(10.0, self.speed * self.air_ratio * self.jump_time)

    def _build(self, platforms, ladders):
        pp = tuple(sorted(set((o['x'], o['y'], o['width'], o['height'])
                              for o in platforms if o['width'] > 0 and o['height'] > 0)))
        ll = tuple(sorted(set((o['x'], o['y'], o['width'], o['height'])
                              for o in ladders if o['width'] > 0 and o['height'] > 0)))
        key = (pp, ll)
        if not pp or key == self.geometry:
            return
        if self.geometry is not None:
            self._clear_motion()
            self.floor_ref = None
        groups = []
        for x, y, w, h in sorted(pp, key=lambda z: (z[1], z[0])):
            if groups and abs(y - groups[-1]['y']) <= 2.5:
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
            gaps = [(spans[i][1], spans[i + 1][0])
                    for i in range(len(spans) - 1)
                    if spans[i + 1][0] > spans[i][1] + 1.0]
            self.rows.append({'y': g['y'], 'spans': spans, 'gaps': gaps})
        if len(self.rows) > 1:
            distances = [self.rows[i + 1]['y'] - self.rows[i]['y']
                         for i in range(len(self.rows) - 1)]
            typical = [x for x in distances if 10.0 <= x <= 50.0]
            self.pitch = self._median(typical or distances)
        self.up = [[] for unused in self.rows]
        self.edges = []
        seen = set()
        for x, y, w, h in ll:
            if len(self.rows) < 2:
                break
            bottom = y + h
            first = min(range(len(self.rows)), key=lambda r: abs(self.rows[r]['y'] - y))
            last = min(range(len(self.rows)), key=lambda r: abs(self.rows[r]['y'] - bottom))
            if last > first + 1 and h > 0.75 * (self.rows[last]['y'] - self.rows[first]['y']):
                pairs = range(first, last)
            else:
                best = min(range(len(self.rows) - 1),
                           key=lambda r: abs(y - self.rows[r]['y'])
                           + abs(bottom - self.rows[r + 1]['y'])
                           + 0.5 * abs(y + bottom - self.rows[r]['y'] - self.rows[r + 1]['y']))
                pairs = [best]
            for r in pairs:
                xc = float(x) + w * 0.5
                ek = (round(xc, 1), self._key(r), self._key(r + 1))
                if ek in seen:
                    continue
                seen.add(ek)
                e = {'x': xc, 'w': float(w), 'u': r, 'l': r + 1, 'key': ek}
                self.up[r + 1].append(e)
                self.edges.append(e)
        self.geometry = key

    def _teach_floor(self, r, foot):
        k = self._key(r)
        samples = self.foot_samples.setdefault(k, [])
        samples.append(float(foot))
        self.foot_samples[k] = samples[-5:]
        self.feet[k] = self._median(self.foot_samples[k])

    def _aim(self, e):
        return e['x'] + self.bias.get(e['key'], 0.0)

    def _destination(self, r):
        target = self.princess['x'] if self.princess else 120.0
        choices = []
        for a, b in self.rows[r]['spans']:
            m = min(3.0, (b - a) * 0.25)
            choices.append(max(a + m, min(b - m, target)))
        return min(choices, key=lambda x: abs(x - target))

    def _camp(self, r, x):
        choices = []
        for a, b in self.rows[r]['spans']:
            if b - a < 12.0:
                continue
            margin = min(17.0, (b - a) * 0.3)
            points = [max(a + margin, min(b - margin, x)), (a + b) * 0.5]
            if b - a > 45.0:
                points.extend([a + (b - a) * 0.35, a + (b - a) * 0.65])
            for z in points:
                cost = abs(z - x) * 0.22
                for upper in range(max(0, r - 2), r):
                    for ga, gb in self.rows[upper]['gaps']:
                        if ga - 8.0 < z < gb + 8.0:
                            cost += 14.0
                    for sa, sb in self.rows[upper]['spans']:
                        if abs(z - sa) < 9.0 or abs(z - sb) < 9.0:
                            cost += 5.0
                for gap in self._gaps(r, x, z):
                    cost += 50.0
                choices.append((cost, z))
        if choices:
            return min(choices)[1]
        return x

    def _gap_key(self, r, gap, d):
        return (self._key(r), round(gap[0], 1), round(gap[1], 1), d)

    def _travel(self, r, a, b):
        cost = abs(a - b) / max(1.0, self.speed)
        d = self._sign(b - a)
        for gap in self._gaps(r, a, b):
            width = gap[1] - gap[0]
            cost += 13.0 + width * 0.2
            if width + 7.0 > self._reach():
                cost += 110.0
            cost += self.gap_bad.get(self._gap_key(r, gap, d), 0) * 50.0
        return cost

    def _route(self, r, x, step):
        if r == 0:
            target = self._destination(r)
            if step - self.floor_since > 35:
                shift = (8.0, -8.0, 0.0)[((step - self.floor_since - 35) // 20) % 3]
                if self._solid(r, target + shift, 2.0):
                    target += shift
            return target, None
        if self.goal is not None:
            e = self.goal['edge']
            if (self.goal['row'] != r or step - self.goal['start'] > 100
                    or self.blocked.get(e['key'], -1) > step):
                self.goal = None
        if self.goal is None:
            memo = {}
            urgency = 80.0 if self.last_bonus is not None and self.last_bonus < 220 else 58.0
            def solve(row, pos):
                mk = (row, round(pos, 1))
                if mk in memo:
                    return memo[mk]
                dest = self._destination(row) if row == 0 else self._camp(row, pos)
                best = (row * urgency + self._travel(row, pos, dest), None)
                for edge in self.up[row]:
                    if self.blocked.get(edge['key'], -1) > step:
                        continue
                    aim = self._aim(edge)
                    tail, unused = solve(edge['u'], aim)
                    value = self._travel(row, pos, aim) + tail
                    value += (self._base(row) - self._base(edge['u'])) / max(0.8, self.climb_speed)
                    value += 2.0 + min(100.0, self.failures.get(edge['key'], 0) * 14.0)
                    if value < best[0]:
                        best = (value, edge)
                memo[mk] = best
                return best
            value, edge = solve(r, x)
            if edge is None:
                return self._camp(r, x), None
            self.goal = {'row': r, 'edge': edge, 'start': step}
        e = self.goal['edge']
        return self._aim(e), e

    def _track(self, objects, dt, player):
        current = []
        for o in objects:
            b = self._box(o)
            b['cat'] = o['category']
            current.append(b)
        pairs = []
        for i, b in enumerate(current):
            for j, old in enumerate(self.bombs):
                if abs(b['x'] - old['x']) > 18.0 * dt or abs(b['y'] - old['y']) > 30.0 * dt:
                    continue
                error = abs(b['x'] - old['x'] - old['vx'] * dt)
                error += abs(b['y'] - old['y'] - old['vy'] * dt) * 0.9
                if b['cat'] != old['cat']:
                    error += 7.0
                pairs.append((error, i, j))
        matches, used = {}, set()
        for error, i, j in sorted(pairs):
            if i not in matches and j not in used:
                matches[i] = j
                used.add(j)
        result = []
        for i, b in enumerate(current):
            b.update(vx=0.0, vy=0.0, age=1, row=None)
            if i in matches:
                old = self.bombs[matches[i]]
                vx = (b['x'] - old['x']) / dt
                vy = (b['y'] - old['y']) / dt
                b['id'] = old['id']
                b['age'] = old['age'] + 1
                b['vx'] = vx if old['age'] < 2 or vx * old['vx'] <= 0 else 0.9 * vx + 0.1 * old['vx']
                b['vy'] = vy if abs(vy - old['vy']) > 2.0 else 0.9 * vy + 0.1 * old['vy']
            else:
                b['id'] = self.next_id
                self.next_id += 1
            if self.rows:
                r = min(range(len(self.rows)), key=lambda z: abs(b['f'] - self.rows[z]['y']))
                k = self._key(r)
                if abs(b['f'] - self.rows[r]['y']) <= 12.0:
                    b['row'] = r
                    if b['age'] == 1:
                        b['vx'] = self.flow.get(k, 0.0)
                        if abs(b['vx']) < 0.1 and player is not None and abs(b['f'] - player['f']) < 13.0:
                            b['vx'] = -self._sign(b['x'] - player['x']) * self.bomb_speed
                    elif abs(b['vy']) < 0.8 and abs(b['vx']) > 0.4:
                        self.flow[k] = b['vx']
                        self.bomb_feet[k] = b['f']
                        self.bomb_speed = max(1.0, min(10.0, 0.9 * self.bomb_speed + 0.1 * abs(b['vx'])))
            result.append(b)
        self.bombs = result

    def _future(self, b, t):
        bx = b['x'] + b['vx'] * t
        by = b['y'] + b['vy'] * t
        uncertainty = 0.3 + (0.55 if b['age'] < 2 else 0.10) * t
        if b['vy'] > 1.3 and self.rows:
            for r in range(len(self.rows)):
                floor = self.bomb_feet.get(self._key(r), self.rows[r]['y'])
                if b['f'] <= floor + 1.0 and by + b['h'] > floor:
                    land_t = max(0.0, (floor - b['f']) / b['vy'])
                    land_x = b['x'] + b['vx'] * land_t
                    if self._solid(r, land_x, 0.0):
                        flow = self.flow.get(self._key(r), b['vx'])
                        bx = land_x + flow * max(0.0, t - land_t)
                        by = floor - b['h']
                        uncertainty += min(4.0, max(0.0, t - land_t) * 0.5)
                        break
        return bx, by, uncertainty

    def _lift(self, t):
        if t <= 0.0 or t >= self.jump_time:
            return 0.0
        k = int(t)
        f = t - k
        def sample(a):
            if a <= 0 or a >= self.jump_time:
                return 0.0
            if a in self.profile:
                return self._median(self.profile[a])
            z = a / self.jump_time
            return 4.0 * self.jump_height * z * (1.0 - z)
        return sample(k) * (1.0 - f) + sample(k + 1) * f

    def _risk(self, p, vx=0.0, vy=0.0, horizon=2.0, jumping=False,
              delay=0.0, pre_vx=0.0, top=None, age=0.0, base=None):
        if not self.bombs:
            return 0.0
        n = max(2, int(horizon * 4.0))
        total = 0.0
        baseline = p['f'] if base is None else base
        for b in self.bombs:
            if abs(b['x'] - p['x']) > 120.0 or abs(b['y'] - p['y']) > 120.0:
                continue
            peak, integral = 0.0, 0.0
            for i in range(1, n + 1):
                t = horizon * i / n
                if jumping:
                    px = p['x'] + pre_vx * min(t, delay) + vx * max(0.0, t - delay)
                    foot = baseline if t < delay else baseline - self._lift(age + t - delay)
                else:
                    px = p['x'] + vx * t
                    foot = p['f'] + vy * t
                if top is not None:
                    foot = max(top, foot)
                bx, by, uncertainty = self._future(b, t)
                radius = max(2.0, (p['w'] + b['w']) * 0.5 - 1.0) + uncertainty
                dx = abs(px - bx)
                overlap = min(by + b['h'] - 0.8, foot - 0.8) - max(by + 0.8, foot - p['h'] + 1.8)
                if dx < radius and overlap > 0.0:
                    horizontal = 0.35 + 0.65 * (1.0 - dx / radius)
                    vertical = min(1.0, overlap / max(2.0, min(b['h'] - 1.0, p['h'] - 2.0)))
                    value = 55.0 * horizontal * (0.3 + 0.7 * vertical) * (1.25 - 0.35 * t / horizon)
                    peak = max(peak, value)
                    integral += value
            total += peak + integral / n * 0.45
        return total

    def _contact(self, p, vx, delay=0.0, pre_vx=0.0):
        best = None
        px = p['x'] + pre_vx * delay
        for b in self.bombs:
            bx, by, uncertainty = self._future(b, delay)
            bf = by + b['h']
            if bf - p['f'] > 7.0 or bf - p['f'] < -max(13.0, b['h'] + 4.0):
                continue
            if abs(b['vy']) > 2.4 and delay == 0.0:
                continue
            dx = bx - px
            rv = b['vx'] - vx
            radius = max(2.5, (p['w'] + b['w']) * 0.5 - 0.5)
            if abs(rv) < 0.12:
                if abs(dx) >= radius:
                    continue
                entry, exit_t = 0.0, self.jump_time + 5.0
            else:
                a, c = (-radius - dx) / rv, (radius - dx) / rv
                entry, exit_t = max(0.0, min(a, c)), max(a, c)
                if exit_t < 0.0:
                    continue
            if entry > self.jump_time + 6.0:
                continue
            clearance = max(2.0, p['f'] - by - 1.5)
            good = []
            for k in range(1, 65):
                t = self.jump_time * k / 65.0
                if self._lift(t) >= clearance:
                    good.append(t)
            if good:
                first, last = good[0], good[-1]
            else:
                first = last = self.jump_time * 0.5
            phase = (entry + exit_t - first - last) * 0.5 - self.timing
            c = {'b': b, 'entry': entry, 'exit': exit_t, 'phase': phase,
                 'fit': exit_t - entry <= last - first - 0.1,
                 'first': first, 'last': last}
            if best is None or entry < best['entry']:
                best = c
        return best

    def _running(self):
        if self.last_action == 3 and self.dx > 0.35:
            return 1
        if self.last_action == 4 and self.dx < -0.35:
            return -1
        return 0

    def _can_jump(self, r, step):
        return r > 0 and step >= self.nojump.get(self._key(r), -1)

    def _jump_eval(self, p, r, vx, delay=0.0, pre_vx=0.0):
        landing = p['x'] + pre_vx * delay + vx * (self.jump_time + 0.4)
        safe = self._solid(r, landing, 2.0)
        if abs(vx) > 0.1:
            earlier = p['x'] + pre_vx * delay + vx * max(0.0, self.jump_time - 0.5)
            safe = safe and self._solid(r, earlier, 0.5)
        risk = self._risk(p, vx, horizon=min(20.0, self.jump_time + delay + 0.4),
                          jumping=True, delay=delay, pre_vx=pre_vx)
        if not safe:
            risk += 250.0
        return {'risk': risk, 'safe': safe, 'contact': self._contact(p, vx, delay, pre_vx)}

    def _start_jump(self, p, r, direction, step, reason, gap=None):
        self.jump = {'start': step, 'x': p['x'], 'base': p['f'], 'row': r,
                     'dir': direction, 'reason': reason, 'gap': gap,
                     'air': False, 'magic': False, 'minimum': p['f'],
                     'samples': {}, 'velocities': [], 'braked': False,
                     'brake_start': None}
        self.event = {'start': step, 'reason': reason, 'row': r, 'gap': gap, 'dir': direction}
        self.climb = None
        self.back = None
        self.phase = None
        return 1

    def _learn_jump(self, j, age, p):
        points = [(float(a), lift) for a, lift in j['samples'].items()
                  if 0 < a < age and lift > 0.0]
        duration = max(3.0, min(24.0, float(age) - 0.25))
        height = j['base'] - j['minimum']
        if len(points) >= 3:
            s2 = sum(t * t for t, h in points)
            s3 = sum(t * t * t for t, h in points)
            s4 = sum(t * t * t * t for t, h in points)
            sy1 = sum(t * h for t, h in points)
            sy2 = sum(t * t * h for t, h in points)
            det = s2 * s4 - s3 * s3
            if abs(det) > 0.001:
                a = (sy1 * s4 - sy2 * s3) / det
                b = (sy2 * s2 - sy1 * s3) / det
                if a > 0.0 and b < -0.02:
                    fitted = -a / b
                    if max(3.0, age - 1.25) <= fitted <= age + 0.5:
                        duration = fitted
                        height = max(height, min(45.0, -a * a / (4.0 * b)))
        self.durations.append(duration)
        self.heights.append(max(5.0, min(45.0, height)))
        self.durations = self.durations[-5:]
        self.heights = self.heights[-5:]
        self.jump_time = self._median(self.durations)
        self.jump_height = self._median(self.heights)
        for a, value in j['samples'].items():
            if 0 < a < self.jump_time and value > 0.0:
                values = self.profile.setdefault(a, [])
                values.append(value)
                self.profile[a] = values[-5:]
        if j['dir'] and not j['braked']:
            distance = abs(p['x'] - j['x']) - self.speed * max(0.0, age - duration)
            if 7.0 <= distance <= 110.0:
                self.ranges.append(distance)
                self.ranges = self.ranges[-5:]
                self.jump_range = self._median(self.ranges)
            if j['velocities']:
                ratio = self._median(j['velocities']) / max(1.0, self.speed)
                self.air_ratio = max(0.4, min(1.8, ratio))
        self.calibrated = True

    def _jump_action(self, p, step):
        j = self.jump
        age = step - j['start']
        lift = j['base'] - p['f']
        j['minimum'] = min(j['minimum'], p['f'])
        if 0 < age <= 30:
            j['samples'][age] = max(0.0, lift)
        if lift > 1.5:
            j['air'] = True
        if 100 <= self.gain <= 200 or lift > self.jump_height + self.pitch * 0.65:
            j['magic'] = True
        if j['dir'] and self._sign(self.dx) == j['dir'] and 0.5 < abs(self.dx) < 16.0:
            j['velocities'].append(abs(self.dx))
        r = self._row(p['f'])
        same = abs(p['f'] - j['base']) <= 2.5 and self.dy >= -0.25
        higher = p['f'] < j['base'] - self.pitch * 0.55 and self.flat >= 2
        if j['air'] and age >= 3 and (same or (higher and (j['magic'] or age > self.jump_time + 2.0))):
            if same and not j['magic'] and j['base'] - j['minimum'] >= 5.0:
                self._learn_jump(j, age, p)
            if higher:
                self._teach_floor(r, p['f'])
                self.goal = None
                self.floor_ref = None
            if j['gap'] is not None and same:
                k = self._gap_key(j['row'], j['gap'], j['dir'])
                if k in self.gap_bad:
                    self.gap_bad[k] = max(0, self.gap_bad[k] - 1)
            self.jump = None
            return None
        if not j['air'] and age >= 3:
            self.nojump[self._key(j['row'])] = step + 60
            self.jump = None
            return None
        if p['f'] > j['base'] + 7.0 or age > max(28.0, self.jump_time * 2.5):
            if j['gap'] is not None:
                k = self._gap_key(j['row'], j['gap'], j['dir'])
                self.gap_bad[k] = self.gap_bad.get(k, 0) + 1
            self.jump = None
            self.goal = None
            return 0
        if j['magic'] and higher:
            return 0
        d = j['dir']
        if not d:
            return 0
        row = j['row']
        speed = max(self.speed * self.air_ratio, abs(self.dx))
        remaining = max(0.0, self.jump_time - age)
        predicted = p['x'] + d * speed * (remaining + 0.4)
        crossed = j['gap'] is None
        if j['gap'] is not None:
            far = j['gap'][1] if d > 0 else j['gap'][0]
            crossed = d * (p['x'] - far) > max(2.0, p['w'] * 0.25)
        brake = crossed and self._solid(row, p['x'], 2.0) and not self._solid(row, predicted, 2.0)
        if age >= self.jump_time * 0.55 and crossed and self._solid(row, p['x'], 2.0):
            moving_risk = self._risk(p, d * speed, horizon=max(0.5, min(2.5, remaining)),
                                     jumping=True, age=age, base=j['base'])
            if moving_risk > 40.0:
                stopped_risk = self._risk(p, horizon=max(0.5, min(2.5, remaining)),
                                          jumping=True, age=age, base=j['base'])
                if stopped_risk + 20.0 < moving_risk:
                    brake = True
        if brake or j['braked']:
            if not j['braked']:
                j['brake_start'] = step
            j['braked'] = True
            spans = self.rows[row]['spans']
            near_edge = p['x'] < spans[0][0] + speed * 2.0 or p['x'] > spans[-1][1] - speed * 2.0
            if step - j['brake_start'] >= 2 and near_edge and self.dx * d > 0.5:
                return 4 if d > 0 else 3
            return 0
        return 3 if d > 0 else 4

    def _defend(self, p, r, desired, step, edge=None):
        direction = 1 if desired == 3 else (-1 if desired == 4 else 0)
        vx = direction * self.speed
        vy = -self.climb_speed if desired == 2 and edge is not None else 0.0
        top = self._base(edge['u']) if edge is not None and desired == 2 else None
        horizon = 3.0 if vy else 2.0
        ordinary = self._risk(p, vx, vy, horizon=horizon, top=top)
        desired_contact = self._contact(p, vx)
        urgent = ordinary > 18.0 or (desired_contact is not None and desired_contact['entry'] < 1.6)
        run = self._running()
        jv = run * self.speed * self.air_ratio
        can_jump = self._can_jump(r, step)
        fire = None
        if can_jump:
            fire = self._jump_eval(p, r, jv)
            contact = fire['contact']
            due = contact is not None and contact['phase'] <= 0.65 and contact['exit'] > 0.1
            if run == 0 and contact is not None and not contact['fit']:
                toward = self._sign(contact['b']['x'] - p['x'])
                if toward and contact['entry'] < self.jump_time + 4.0 and self._walkable(r, p, toward):
                    prospect = self._jump_eval(p, r, toward * self.speed * self.air_ratio,
                                               delay=1.0, pre_vx=toward * self.speed)
                    future_contact = prospect['contact']
                    first_risk = self._risk(p, toward * self.speed, horizon=1.0)
                    if (prospect['safe'] and prospect['risk'] < 22.0 and first_risk < 10.0
                            and future_contact is not None and future_contact['phase'] < 1.5):
                        return 3 if toward > 0 else 4
            if due and fire['safe'] and fire['risk'] < 25.0:
                return self._start_jump(p, r, run, step, 'bomb')
            if run and (due or urgent or fire['risk'] > 45.0):
                stationary = self._jump_eval(p, r, 0.0, delay=1.0)
                wait_risk = self._risk(p, horizon=1.1)
                if (stationary['safe'] and stationary['contact'] is not None
                        and stationary['risk'] + 9.0 < fire['risk'] and wait_risk < 12.0
                        and stationary['contact']['entry'] > 0.1):
                    return 0
            if due and urgent and fire['safe'] and fire['risk'] + 5.0 < ordinary:
                return self._start_jump(p, r, run, step, 'bomb')
        if not urgent:
            return None
        choices = []
        stationary_risk = self._risk(p, horizon=2.5)
        choices.append((stationary_risk + 2.0, 0))
        if desired == 2 and edge is not None:
            choices.append((ordinary - 2.0, 2))
        for d in (-1, 1):
            if not self._walkable(r, p, d):
                continue
            risk = self._risk(p, d * self.speed, horizon=2.5)
            if not self._solid(r, p['x'] + d * self.speed * 2.0, 1.0):
                risk += 40.0
            if d == direction:
                risk -= 2.0
            choices.append((risk + 1.0, 3 if d > 0 else 4))
        best = min(choices)
        if fire is not None and fire['safe'] and fire['risk'] < best[0] + 1.0:
            contact = fire['contact']
            if contact is not None and contact['phase'] <= 1.0:
                return self._start_jump(p, r, run, step, 'bomb')
        if best[1] == desired and best[0] < 20.0:
            return None
        return best[1]

    def _begin_climb(self, p, e, step, moving=False):
        self.climb = {'edge': e, 'start': step, 'try_start': step,
                      'base': self._base(e['l']) if moving else p['f'],
                      'moving': moving, 'idle': 0, 'phase': 'try',
                      'tried': [], 'target': p['x'], 'wait': 0}
        self.back = None
        return 2

    def _climb_done(self, c, p):
        e = c['edge']
        upper = e['u']
        if abs(p['f'] - self._base(upper)) < self.pitch * 0.55:
            self._teach_floor(upper, p['f'])
        else:
            r = self._row(p['f'])
            if abs(p['f'] - self._base(r)) < self.pitch * 0.35:
                self._teach_floor(r, p['f'])
        self.climb = None
        self.goal = None
        self.floor_ref = None

    def _climb_action(self, p, step):
        c = self.climb
        e = c['edge']
        progress = c['base'] - p['f']
        if not c['moving'] and progress > 0.6:
            c['moving'] = True
            self.bias[e['key']] = max(-12.0, min(12.0, p['x'] - e['x']))
            self._teach_floor(e['l'], c['base'])
            self.failures[e['key']] = 0
            self.blocked[e['key']] = -1
        if c['moving']:
            if self.last_action == 2 and abs(self.dy) < 0.3:
                c['idle'] += 1
            elif abs(self.dy) > 0.3:
                c['idle'] = 0
            target = self._base(e['u'])
            if (p['f'] < target - 4.0
                    or c['idle'] >= 2 and progress > self.pitch * 0.35
                    and abs(p['f'] - target) < self.pitch * 0.45):
                self._climb_done(c, p)
                return None
            if c['idle'] >= 4 and progress > self.pitch * 0.55:
                self._climb_done(c, p)
                return None
            if c['idle'] >= 7 or step - c['start'] > 100:
                self.climb = None
                self.goal = None
                self.blocked[e['key']] = step + 70
                self.recovery = 2
                return 5
            up_risk = self._risk(p, vy=-self.climb_speed, horizon=2.7, top=target)
            if up_risk > 22.0:
                wait_risk = self._risk(p, horizon=2.7)
                down_risk = self._risk(p, vy=self.climb_speed, horizon=2.0)
                if wait_risk + 12.0 < up_risk and c['wait'] < 10:
                    c['wait'] += 1
                    return 0
                if down_risk + 25.0 < up_risk and progress > 5.0:
                    c['wait'] = 0
                    return 5
            c['wait'] = 0
            return 2
        if c['phase'] == 'adjust':
            delta = c['target'] - p['x']
            if abs(delta) > max(1.1, self.speed * 0.51):
                d = self._sign(delta)
                if self._walkable(e['l'], p, d) and self.walk_stuck < 2:
                    return 3 if d > 0 else 4
                c['phase'] = 'try'
                c['try_start'] = step
                c['base'] = p['f']
                return 2
            c['phase'] = 'try'
            c['try_start'] = step
            c['base'] = p['f']
            return 2
        if step - c['try_start'] < 2:
            return 2
        c['tried'].append(p['x'])
        ideal = self._aim(e)
        radius = max(10.0, (e['w'] + p['w']) * 0.5 + 3.0)
        candidates = []
        for k in range(-4, 5):
            x = p['x'] + k * self.speed
            if abs(x - ideal) > radius or not self._solid(e['l'], x, 0.7):
                continue
            if any(abs(x - old) < max(0.8, self.speed * 0.6) for old in c['tried']):
                continue
            candidates.append(x)
        if not candidates or len(c['tried']) >= 6:
            n = self.failures.get(e['key'], 0) + 1
            self.failures[e['key']] = n
            self.blocked[e['key']] = step + min(180, 35 * n)
            if e['key'] not in self.wall_used:
                options = []
                for a, b in self.rows[e['l']]['spans']:
                    if a <= p['x'] <= b:
                        if a <= 1.0:
                            options.append((p['x'] - a, -1))
                        if b >= 159.0:
                            options.append((b - p['x'], 1))
                if options:
                    self.wall_used.add(e['key'])
                    distance, d = min(options)
                    self.phase = {'row': e['l'], 'dir': d, 'key': e['key'],
                                  'start': step, 'limit': distance / max(1.0, self.speed) + 12.0}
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
                if abs(b['f'] - p['f']) < 11.0 and abs(b['x'] - p['x']) < 20.0:
                    return 1
        ladders = [o for o in objects if o['category'] == 'Ladder'
                   and o['y'] < p['f'] - 5.0 and abs(o['y'] + o['height'] - p['f']) < 20.0]
        if ladders:
            l = min(ladders, key=lambda o: abs(o['x'] + o['width'] * 0.5 - p['x'])
                    + 2.0 * abs(o['y'] + o['height'] - p['f']))
            delta = l['x'] + l['width'] * 0.5 - p['x']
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
        lives, bonus, score = None, None, None
        for o in objects:
            cat = o['category']
            if cat == 'Platform':
                platforms.append(o)
            elif cat == 'Ladder':
                ladders.append(o)
            elif cat in ('Bomb', 'MagicBomb'):
                bombs.append(o)
            elif cat == 'Player' and o['width'] > 0 and o['height'] > 0:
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
        if new_life:
            if self.event is not None and self.lost_step is not None:
                age = self.lost_step - self.event['start']
                if self.event['reason'] == 'bomb' and 0 <= age <= self.jump_time + 2.0:
                    if age < self.jump_time * 0.55:
                        self.timing = min(1.1, self.timing + 0.4)
                    else:
                        self.timing = max(-0.8, self.timing - 0.3)
            self.wall_used = set()
        if new_life or new_round:
            self._clear_motion()
            self.prev = None
            self.floor_ref = None
            self.flat = 0
            self.event = None
        p = self._box(max(players, key=lambda o: o['width'] * o['height'])) if players else None
        self._track(bombs, dt, p)
        if p is None:
            if self.missing == 0:
                self.lost_step = step
            self.missing += dt
            if self.missing >= 2:
                self._clear_motion()
                self.floor_ref = None
            return self._emit(0, None, step)
        self.missing = 0
        self.lost_step = None
        if self.prev is not None:
            self.dx = (p['x'] - self.prev['x']) / dt
            self.dy = (p['f'] - self.prev['f']) / dt
            if abs(p['x'] - self.prev['x']) > 45.0 or p['f'] - self.prev['f'] > self.pitch * 1.4:
                self._clear_motion()
                self.floor_ref = None
                self.dx = self.dy = 0.0
                self.flat = 0
            elif self.prev['f'] - p['f'] > self.pitch * 0.8:
                self.climb = None
                self.goal = None
                self.back = None
                self.floor_ref = None
                if self.jump is not None:
                    self.jump['magic'] = True
            stationary = abs(self.dx) + abs(self.dy) < 0.3
            self.still = self.still + dt if stationary else 0
            self.walk_stuck = self.walk_stuck + dt if stationary and self.last_action in (3, 4) else 0
        else:
            self.dx = self.dy = 0.0
            self.still = self.walk_stuck = 0
        self.flat = self.flat + dt if abs(self.dy) < 0.3 else 0
        if not self.rows:
            return self._emit(self._basic(objects), p, step)
        if self.jump is None and (self.climb is None or not self.climb['moving']):
            if (self.last_ground and self.last_action in (3, 4) and abs(self.dy) < 0.35
                    and 0.5 <= abs(self.dx) <= 14.0
                    and self._sign(self.dx) == (1 if self.last_action == 3 else -1)):
                self.walk_samples.append(abs(self.dx))
                self.walk_samples = self.walk_samples[-15:]
                self.speed = max(0.8, min(14.0, self._median(self.walk_samples)))
            if self.flat >= 2:
                r = self._row(p['f'])
                diff = p['f'] - self.rows[r]['y']
                if self._solid(r, p['x'], 0.0) and abs(diff - self.offset) < self.pitch * 0.48:
                    self._teach_floor(r, p['f'])
                    if not self.offsets or abs(diff - self.offset) < 4.0:
                        self.offsets.append(diff)
                        self.offsets = self.offsets[-15:]
                        self.offset = self._median(self.offsets)
        if self.climb is not None and self.last_action == 2 and -12.0 < self.dy < -0.35:
            self.climb_speed = max(0.6, min(12.0, 0.65 * self.climb_speed + 0.35 * abs(self.dy)))
        if self.jump is not None:
            action = self._jump_action(p, step)
            if action is not None:
                return self._emit(action, p, step)
        if self.climb is not None and self.climb['moving']:
            action = self._climb_action(p, step)
            if action is not None:
                return self._emit(action, p, step)
        r = self._row(p['f'])
        ground = abs(p['f'] - self._base(r)) <= 4.0 and abs(self.dy) <= 1.2
        if self.recovery > 0:
            self.recovery -= 1
            return self._emit(5, p, step)
        if self.climb is not None:
            c = self.climb
            if ground and c['edge']['l'] != r:
                self.climb = None
                self.goal = None
            else:
                d = self._sign(c['target'] - p['x']) if c['phase'] == 'adjust' else 0
                desired = (3 if d > 0 else 4) if d else 2
                action = self._defend(p, r, desired, step, c['edge'])
                if action is not None:
                    return self._emit(action, p, step, ground and action in (0, 3, 4))
                action = self._climb_action(p, step)
                if action is not None:
                    return self._emit(action, p, step, ground and action in (0, 3, 4))
        r = self._row(p['f'])
        ground = abs(p['f'] - self._base(r)) <= 4.0 and abs(self.dy) <= 1.2
        if not ground:
            nearby = [e for e in self.edges
                      if self._base(e['u']) + 3.5 < p['f'] < self._base(e['l']) - 3.5
                      and abs(p['x'] - self._aim(e)) < max(5.0, e['w'] * 0.5 + 3.0)]
            if nearby and self.dy <= 0.3 and (self.last_action == 2 or self.flat >= 3):
                e = min(nearby, key=lambda e: abs(p['x'] - self._aim(e)))
                return self._emit(self._begin_climb(p, e, step, True), p, step)
            if self.flat >= 3 and self._solid(r, p['x'], 0.0):
                self._teach_floor(r, p['f'])
                ground = True
            else:
                action = 2 if self.last_action == 2 and self.dy < 0.0 else 0
                return self._emit(action, p, step)
        if r != self.floor_ref:
            self.floor_ref = r
            self.floor_since = step
            self.goal = None
            self.back = None
        if not self.probe_tried and self.flat >= 2 and self._can_jump(r, step):
            clear = all(abs(b['x'] - p['x']) > 55.0 or abs(b['f'] - p['f']) > self.pitch * 1.6
                        for b in self.bombs)
            if clear and self._risk(p, jumping=True, horizon=self.jump_time + 0.5) < 3.0:
                if self._running():
                    return self._emit(0, p, step, True)
                self.probe_tried = True
                return self._emit(self._start_jump(p, r, 0, step, 'probe'), p, step)
        if self.phase is not None:
            phase = self.phase
            d = phase['dir']
            if (phase['row'] != r or step - phase['start'] > phase['limit']
                    or self.walk_stuck >= 2 or not self._walkable(r, p, d)):
                self.blocked[phase['key']] = step - 1
                self.phase = None
                self.goal = None
            else:
                desired = 3 if d > 0 else 4
                action = self._defend(p, r, desired, step)
                if action is None:
                    action = desired
                return self._emit(action, p, step, action in (0, 3, 4))
        target, edge = self._route(r, p['x'], step)
        if r > 0 and self._can_jump(r, step) and self.back is None:
            magic = [b for b in self.bombs if b['cat'] == 'MagicBomb'
                     and abs(b['f'] - p['f']) < 11.0 and abs(b['vy']) < 1.8
                     and 16.0 < abs(b['x'] - p['x']) < 60.0
                     and (b['x'] - p['x']) * b['vx'] <= 0.0]
            if magic:
                b = min(magic, key=lambda b: abs(b['x'] - p['x']))
                d = self._sign(b['x'] - p['x'])
                endpoint = p['x'] + d * (self._reach() + self.speed)
                intercept = p['x'] + d * min(28.0, abs(b['x'] - p['x']) * 0.6)
                if self._solid(r, endpoint, 3.0) and not self._gaps(r, p['x'], intercept):
                    target, edge = intercept, None
        tolerance = max(1.2, min(4.5, self.speed * 0.51))
        delta = target - p['x']
        d = self._sign(delta) if abs(delta) > tolerance else 0
        backing = False
        if self.back is not None:
            if self.back['row'] != r:
                self.back = None
            else:
                delta_back = self.back['x'] - p['x']
                if abs(delta_back) <= tolerance:
                    self.back = None
                else:
                    d = self._sign(delta_back)
                    backing = True
        desired = (3 if d > 0 else 4) if d else (2 if edge is not None or r == 0 else 0)
        gap = None
        if d and not backing:
            gaps = self._gaps(r, p['x'], target)
            if gaps:
                gap = min(gaps, key=lambda g: g[0]) if d > 0 else max(gaps, key=lambda g: g[1])
        if gap is not None:
            distance = gap[0] - p['x'] if d > 0 else p['x'] - gap[1]
            width = gap[1] - gap[0]
            reach = self._reach()
            launch = min(11.0, max(2.5, (reach - width - 3.0) * 0.45))
            threshold = max(self.speed + min(3.5, p['w'] * 0.3), launch)
            if distance <= threshold:
                allowed = self._can_jump(r, step) and width + 4.0 < reach
                if not allowed:
                    if edge is not None:
                        self.blocked[edge['key']] = step + 80
                        self.goal = None
                    action = self._defend(p, r, 0, step)
                    return self._emit(0 if action is None else action, p, step, True)
                if self._running() == d:
                    check = self._jump_eval(p, r, d * self.speed * self.air_ratio)
                    wait = self._risk(p, horizon=1.5)
                    if check['safe'] and (check['risk'] < 45.0 or check['risk'] < wait):
                        return self._emit(self._start_jump(p, r, d, step, 'gap', gap), p, step)
                    if edge is not None:
                        self.blocked[edge['key']] = step + 60
                        self.goal = None
                    action = self._defend(p, r, 0, step)
                    return self._emit(0 if action is None else action, p, step, True)
                backx = p['x'] - d * (self.speed * 2.0 + 1.0)
                for a, b in self.rows[r]['spans']:
                    if a - 1.0 <= p['x'] <= b + 1.0:
                        backx = max(a + 2.0, min(b - 2.0, backx))
                        break
                bd = self._sign(backx - p['x'])
                if bd and self._walkable(r, p, bd):
                    self.back = {'row': r, 'x': backx}
                    action = self._defend(p, r, 3 if bd > 0 else 4, step)
                    if action is None:
                        action = 3 if bd > 0 else 4
                    return self._emit(action, p, step, action in (0, 3, 4))
                if self._walkable(r, p, d):
                    return self._emit(desired, p, step, True)
                return self._emit(0, p, step, True)
        action = self._defend(p, r, desired, step, edge if desired == 2 else None)
        if action is not None:
            return self._emit(action, p, step, action in (0, 3, 4))
        if d == 0 and edge is not None:
            return self._emit(self._begin_climb(p, edge, step), p, step)
        if d:
            if (self.calibrated and not self.run_probe_tried and self.jump_range <= 0.0
                    and gap is not None and self._running() == d and self._can_jump(r, step)):
                endpoint = p['x'] + d * (self._reach() + self.speed * 2.0)
                if (self._solid(r, endpoint, 4.0) and not self._gaps(r, p['x'], endpoint)
                        and self._risk(p, d * self.speed, horizon=self.jump_time + 0.5, jumping=True) < 3.0):
                    self.run_probe_tried = True
                    return self._emit(self._start_jump(p, r, d, step, 'run_probe'), p, step)
            if self.walk_stuck >= 3:
                nearby = [e for e in self.up[r] if abs(p['x'] - self._aim(e)) < 11.0]
                if nearby:
                    e = min(nearby, key=lambda e: abs(p['x'] - self._aim(e)))
                    return self._emit(self._begin_climb(p, e, step), p, step)
                if self.still > 10 and self._can_jump(r, step):
                    return self._emit(self._start_jump(p, r, 0, step, 'unstick'), p, step)
            if self._walkable(r, p, d):
                return self._emit(desired, p, step, True)
            if edge is not None:
                self.blocked[edge['key']] = step + 60
                self.goal = None
            return self._emit(0, p, step, True)
        return self._emit(desired, p, step, True)

    def act(self, observation):
        try:
            return int(self._act(observation))
        except Exception:
            self._clear_motion()
            self.prev = None
            self.last_step = int(observation.get('episode_step', 0))
            action = int(self._basic(observation.get('objects', [])))
            self.last_action = action
            return action
