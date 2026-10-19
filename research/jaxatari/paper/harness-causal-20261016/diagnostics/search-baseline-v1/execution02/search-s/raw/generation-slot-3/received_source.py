class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.prev = None
        self.prev_step = -1
        self.last_action = 0
        self.last_bonus = None
        self.walk = 4.0
        self.walk_samples = []
        self.climb_speed = 3.0
        self.jump_time = 7.0
        self.foot_offset = 0.0
        self.flat = 0
        self.still = 0
        self.jump = None
        self.climb = None
        self.runup = None
        self.cooldown = -1
        self.tracks = []
        self.next_track = 0
        self.bad_ladders = {}

    @staticmethod
    def _sign(x):
        return 1 if x > 0 else (-1 if x < 0 else 0)

    @staticmethod
    def _action(direction):
        return 3 if direction > 0 else (4 if direction < 0 else 0)

    @staticmethod
    def _clamp(x, lo, hi):
        return max(lo, min(hi, x))

    def _layout(self, objects):
        platforms = sorted((o for o in objects if o['category'] == 'Platform' and o['width'] > 0), key=lambda o: (o['y'], o['x']))
        rows = []
        for o in platforms:
            y = float(o['y'])
            interval = (float(o['x']), float(o['x'] + o['width']))
            if rows and abs(rows[-1]['y'] - y) <= 2:
                rows[-1]['segments'].append(interval)
            else:
                rows.append({'y': y, 'segments': [interval]})
        for row in rows:
            merged = []
            for a, b in sorted(row['segments']):
                if merged and a <= merged[-1][1] + 1:
                    merged[-1] = (merged[-1][0], max(b, merged[-1][1]))
                else:
                    merged.append((a, b))
            row['segments'] = merged
        links = []
        used = set()
        if len(rows) >= 2:
            for o in objects:
                if o['category'] != 'Ladder' or o['height'] <= 0:
                    continue
                top = float(o['y'])
                bottom = float(o['y'] + o['height'])
                x = float(o['x']) + o['width'] * 0.5
                upper = min(range(len(rows)), key=lambda i: abs(rows[i]['y'] - top))
                lower = min(range(len(rows)), key=lambda i: abs(rows[i]['y'] - bottom))
                if upper >= lower:
                    choices = []
                    for i in range(len(rows) - 1):
                        for j in range(i + 1, len(rows)):
                            error = abs(rows[i]['y'] - top) + abs(rows[j]['y'] - bottom)
                            choices.append((error, i, j))
                    if not choices:
                        continue
                    error, upper, lower = min(choices)
                    if error > 22:
                        continue
                for lo in range(lower, upper, -1):
                    hi = lo - 1
                    key = (lo, hi, round(x, 1))
                    if key not in used:
                        used.add(key)
                        links.append({'lo': lo, 'hi': hi, 'x': x, 'low': rows[lo]['y'], 'high': rows[hi]['y']})
        links.sort(key=lambda q: (q['lo'], q['x'], q['hi']))
        return rows, links

    def _track_bombs(self, objects, step):
        detections = []
        for o in objects:
            if o['category'] in ('Bomb', 'MagicBomb'):
                detections.append({'x': o['x'] + o['width'] * 0.5,
                                   'top': float(o['y']),
                                   'bottom': float(o['y'] + o['height']),
                                   'w': float(o['width']),
                                   'h': float(o['height']),
                                   'cat': o['category']})
        candidates = []
        for i, d in enumerate(detections):
            for j, old in enumerate(self.tracks):
                dt = max(1, step - old['step'])
                if dt > 3 or d['cat'] != old['cat']:
                    continue
                error = abs(d['x'] - old['x'] - old['vx'] * dt)
                error += 1.15 * abs(d['bottom'] - old['bottom'] - old['vy'] * dt)
                if error < 31:
                    candidates.append((error, i, j))
        assignments = {}
        taken = set()
        for error, i, j in sorted(candidates):
            if i not in assignments and j not in taken:
                assignments[i] = j
                taken.add(j)
        tracks = []
        for i, d in enumerate(detections):
            if i in assignments:
                old = self.tracks[assignments[i]]
                dt = max(1, step - old['step'])
                vx = self._clamp((d['x'] - old['x']) / dt, -14.0, 14.0)
                vy = self._clamp((d['bottom'] - old['bottom']) / dt, -20.0, 20.0)
                if old['seen'] >= 2 and vx * old['vx'] > 0:
                    vx = 0.75 * vx + 0.25 * old['vx']
                if old['seen'] >= 2 and vy * old['vy'] > 0:
                    vy = 0.8 * vy + 0.2 * old['vy']
                d.update(vx=vx, vy=vy, seen=old['seen'] + 1, ident=old['ident'], step=step)
            else:
                self.next_track += 1
                d.update(vx=0.0, vy=0.0, seen=1, ident=self.next_track, step=step)
            tracks.append(d)
        self.tracks = tracks
        return tracks

    def _legal_x(self, row, x, margin=4.0):
        choices = []
        for a, b in row['segments']:
            m = min(margin, (b - a) * 0.35)
            choices.append(self._clamp(x, a + m, b - m))
        return min(choices, key=lambda q: abs(q - x)) if choices else x

    def _travel(self, row, x, target):
        cost = abs(target - x) / max(1.0, self.walk)
        lo, hi = sorted((x, target))
        segments = row['segments']
        for i in range(len(segments) - 1):
            a, b = segments[i][1], segments[i + 1][0]
            if b - a > 2 and lo < b and hi > a:
                cost += 3.0 + (b - a) / max(1.0, self.walk)
                if b - a > self.walk * self.jump_time - 5:
                    cost += 70
        return cost

    def _route(self, s, row_index, goal_x):
        rows, links = s['rows'], s['links']
        by_row = {}
        for link in links:
            by_row.setdefault(link['lo'], []).append(link)
        memo = {}

        def solve(index, x):
            key = (index, round(x, 2))
            if key in memo:
                return memo[key]
            row = rows[index]
            goal = self._legal_x(row, goal_x, s['w'] * 0.5 + 1)
            best = (row['y'], self._travel(row, x, goal), None)
            for link in by_row.get(index, ()):
                future_y, future_cost, unused = solve(link['hi'], link['x'])
                cost = self._travel(row, x, link['x'])
                cost += (link['low'] - link['high']) / max(1.0, self.climb_speed) + 1.0 + future_cost
                bad_key = (round(link['x'], 1), round(link['low'], 1), round(link['high'], 1))
                if self.bad_ladders.get(bad_key, -1) > s['step']:
                    cost += 45
                if index == row_index:
                    for b in s['bombs']:
                        if abs(b['bottom'] - link['high']) < 9 and abs(b['x'] - link['x']) < 24:
                            cost += 2.0
                if future_y < best[0] - 0.5 or (abs(future_y - best[0]) <= 0.5 and cost < best[1] - 0.01):
                    best = (future_y, cost, link)
            memo[key] = best
            return best

        return solve(row_index, s['x'])[2]

    def _hole(self, row, x, target, direction):
        segments = row['segments']
        gaps = [(segments[i][1], segments[i + 1][0]) for i in range(len(segments) - 1)
                if segments[i + 1][0] - segments[i][1] > 2]
        if direction > 0:
            for a, b in gaps:
                if x < b - 1 and target > a + 1:
                    return a - x, b - a, a, b
        elif direction < 0:
            for a, b in reversed(gaps):
                if x > a + 1 and target < b - 1:
                    return x - b, b - a, a, b
        return None

    def _safe_move(self, s, row, direction, count=2.5):
        end = s['x'] + direction * self.walk * count
        for a, b in row['segments']:
            if a + 1 <= s['x'] <= b - 1 and a + 2 <= end <= b - 2:
                return True
        return False

    def _falling_dodge(self, s, row, direction):
        for b in s['bombs']:
            if b['vy'] <= 1.2 or b['bottom'] >= s['g'] - 2:
                continue
            t = (s['y'] - b['bottom']) / b['vy']
            if not -0.5 <= t <= 3.5:
                continue
            t = max(0.0, t)
            bx = b['x'] + b['vx'] * t
            px = s['x'] + direction * self.walk * t
            radius = (s['w'] + b['w']) * 0.5 + 3
            if abs(bx - px) < radius:
                away = self._sign(s['x'] - bx)
                if not away:
                    away = direction or (1 if s['x'] < 80 else -1)
                if self._safe_move(s, row, away):
                    return away
                if self._safe_move(s, row, -away):
                    return -away
        return None

    def _bomb_threat(self, s, direction):
        best = None
        lead = max(2.1, min(3.6, self.jump_time * 0.4 + 0.3))
        for b in s['bombs']:
            dx = b['x'] - s['x']
            vx = b['vx']
            if b['seen'] == 1:
                vx = -2.5 * self._sign(dx)
            relative = vx - direction * self.walk
            radius = (s['w'] + b['w']) * 0.5 + 2
            if dx * relative < -0.1:
                t = -dx / relative
            elif abs(dx) < radius + 2:
                t = 0.0
            else:
                continue
            if t < -0.2 or t > lead:
                continue
            if b['vy'] > 1.2 and b['bottom'] < s['y'] - 2:
                continue
            same_floor = b['bottom'] > s['y'] + 1 and b['top'] < s['g'] + 4 and abs(b['bottom'] - s['g']) < 13
            future_bottom = b['bottom'] + b['vy'] * min(t, 4)
            future_top = future_bottom - b['h']
            predicted = future_bottom > s['y'] - 1 and future_top < s['g'] + 3
            if not same_floor and not predicted:
                continue
            if b['top'] > s['g'] + 4:
                continue
            if best is None or t < best:
                best = t
        return best

    def _start_jump(self, s, reason):
        direction = 0
        if self.last_action == 3 and s['dx'] > 0.1:
            direction = 1
        elif self.last_action == 4 and s['dx'] < -0.1:
            direction = -1
        self.jump = {'t': s['step'], 'base': s['g'], 'x': s['x'], 'dir': direction,
                     'reason': reason, 'air': False, 'rise': 0.0, 'tries': 0}
        self.climb = None
        return 1

    def _jump_action(self, s):
        j = self.jump
        age = s['step'] - j['t']
        rise = j['base'] - s['g']
        j['rise'] = max(j['rise'], rise)
        if rise > 1.5 or s['dy'] < -0.5:
            j['air'] = True
        near = min((abs(r['y'] - s['g']) for r in s['rows']), default=999)
        landed = j['air'] and age >= 3 and s['dy'] >= -0.25 and s['g'] >= j['base'] - 2.5
        higher_landing = j['air'] and age >= max(4, self.jump_time * 0.65) and self.flat >= 2 and near <= 5
        if landed or higher_landing:
            if abs(s['g'] - j['base']) <= 6 and 3 <= age <= 16 and j['rise'] > 3:
                self.jump_time = self._clamp(0.65 * self.jump_time + 0.35 * age, 4.0, 13.0)
            self.jump = None
            self.cooldown = s['step'] + 1
            return None
        if not j['air'] and age >= 3:
            if j['tries'] == 0:
                j['tries'] = 1
                j['t'] = s['step']
                j['base'] = s['g']
                return 1
            self.jump = None
            self.cooldown = s['step'] + 3
            return None
        if age > max(18, self.jump_time * 2 + 3):
            self.jump = None
            return None
        return self._action(j['dir'])

    def _begin_climb(self, s, link):
        self.climb = {'x': link['x'], 'low': link['low'], 'high': link['high'],
                      't': s['step'], 'last_g': s['g'], 'started': False,
                      'stall': 0, 'attempts': 0, 'probe': 0}
        self.runup = None
        return 2

    def _climb_action(self, s):
        c = self.climb
        age = s['step'] - c['t']
        progress = c['last_g'] - s['g']
        c['last_g'] = s['g']
        if progress > 0.35:
            c['started'] = True
            c['stall'] = 0
            self.climb_speed = self._clamp(0.8 * self.climb_speed + 0.2 * progress, 0.7, 8.0)
        else:
            c['stall'] += 1
        if c['started']:
            if s['g'] <= c['high'] + 6 and s['dy'] >= -0.25:
                self.climb = None
                return None
            if s['g'] < c['high'] - 12:
                self.climb = None
                return None
            if c['stall'] > 9:
                nearest = min(s['rows'], key=lambda r: abs(r['y'] - s['g']))
                if abs(nearest['y'] - s['g']) < 9 and nearest['y'] < c['low'] - 7:
                    self.climb = None
                    return None
            if age < 95:
                return 2
        else:
            if self.last_action == 2:
                c['attempts'] += 1
                if c['attempts'] % 3 == 0:
                    c['probe'] += 1
            offsets = (0, -4, 4, -8, 8, -2, 2)
            aim = c['x'] + offsets[c['probe'] % len(offsets)]
            tolerance = max(1.6, min(3.0, self.walk * 0.52 + 0.3))
            if age < 75 and c['attempts'] < 23:
                if abs(aim - s['x']) > tolerance:
                    return self._action(self._sign(aim - s['x']))
                return 2
        key = (round(c['x'], 1), round(c['low'], 1), round(c['high'], 1))
        self.bad_ladders[key] = s['step'] + 80
        self.climb = None
        return None

    def _entry_danger(self, s, link):
        if s['bonus'] is not None and s['bonus'] < 100:
            return False
        distance = link['low'] - link['high']
        first = max(0.0, (distance - s['h'] + 2) / max(1.0, self.climb_speed))
        last = distance / max(1.0, self.climb_speed) + 1.5
        for b in s['bombs']:
            if abs(b['bottom'] - link['high']) > 8 or abs(b['vy']) > 1.5:
                continue
            if b['seen'] >= 2 and abs(b['vx']) > 0.25:
                crossing = (link['x'] - b['x']) / b['vx']
                if first - 0.6 <= crossing <= last + 0.5:
                    return True
            elif b['seen'] == 1 and abs(b['x'] - link['x']) < 14:
                return True
        return False

    def _runup_action(self, s, row):
        r = self.runup
        if s['step'] - r['t'] > 25 or abs(row['y'] - r['row']) > 7:
            self.runup = None
            return None
        back = -r['dir']
        if abs(s['x'] - r['aim']) > max(2.0, self.walk * 0.55):
            threat = self._bomb_threat(s, back)
            if threat is not None and threat < 2:
                self.runup = None
                return self._start_jump(s, 'bomb')
            return self._action(back)
        direction = r['dir']
        self.runup = None
        return self._action(direction)

    def _fallback(self, s, objects):
        ladders = [o for o in objects if o['category'] == 'Ladder' and o['y'] < s['g']]
        if not ladders:
            return 2
        ladder = min(ladders, key=lambda o: abs(o['y'] + o['height'] - s['g']) * 2 + abs(o['x'] + o['width'] * 0.5 - s['x']))
        dx = ladder['x'] + ladder['width'] * 0.5 - s['x']
        direction = self._sign(dx) if abs(dx) > 3 else 0
        if self._bomb_threat(s, direction) is not None and s['step'] >= self.cooldown:
            return self._start_jump(s, 'bomb')
        return self._action(direction) if direction else 2

    def _decide(self, s, objects):
        if self.jump is not None:
            action = self._jump_action(s)
            if action is not None:
                return action
        if not s['rows']:
            return self._fallback(s, objects)
        if self.climb is None and self.last_action == 2 and s['dy'] < -0.4:
            candidates = [q for q in s['links'] if q['high'] - 4 <= s['g'] <= q['low'] + 4 and abs(q['x'] - s['x']) < 8]
            if candidates:
                link = min(candidates, key=lambda q: abs(q['x'] - s['x']) + abs(q['low'] - s['g']) * 0.1)
                self._begin_climb(s, link)
                self.climb['started'] = True
        if self.climb is not None:
            action = self._climb_action(s)
            if action is not None:
                return action
        row_index = min(range(len(s['rows'])), key=lambda i: abs(s['rows'][i]['y'] - s['g']))
        row = s['rows'][row_index]
        if self.runup is not None:
            action = self._runup_action(s, row)
            if action is not None:
                return action
        if abs(s['g'] - row['y']) > 10 and abs(s['dy']) > 0.8:
            below = [r for r in s['rows'] if r['y'] >= s['g'] - 2]
            landing = min(below, key=lambda r: r['y']) if below else row
            aim = self._legal_x(landing, s['x'], s['w'] * 0.5 + 1)
            if abs(aim - s['x']) > 2:
                return self._action(self._sign(aim - s['x']))
            return self.last_action if self.last_action in (3, 4) else 0
        princesses = [o for o in objects if o['category'] == 'Princess']
        goal_x = princesses[0]['x'] + princesses[0]['width'] * 0.5 if princesses else 80.0
        link = self._route(s, row_index, goal_x)
        target = link['x'] if link else self._legal_x(row, goal_x, s['w'] * 0.5 + 1)
        tolerance = max(2.0, min(3.6, self.walk * 0.55 + 0.4))
        direction = self._sign(target - s['x']) if abs(target - s['x']) > tolerance else 0
        gap = self._hole(row, s['x'], target, direction) if direction else None
        if gap is not None:
            distance, width, a, b = gap
            reach = self.walk * self.jump_time
            launch = min(self.walk * self.jump_time * 0.42 - width * 0.5, reach - width - 4)
            launch = self._clamp(launch, max(2.5, self.walk * 0.65), 11.0)
            if distance <= launch + self.walk * 0.2:
                if self.last_action == self._action(direction) and s['dx'] * direction > 0.2:
                    return self._start_jump(s, 'gap')
                retreat = s['x'] - direction * max(8.0, self.walk * 2)
                retreat = self._legal_x(row, retreat, s['w'] * 0.5 + 1)
                if (s['x'] - retreat) * direction > max(2.0, self.walk * 0.7):
                    self.runup = {'t': s['step'], 'dir': direction, 'aim': retreat, 'row': row['y']}
                    return self._action(-direction)
                return self._action(direction)
        dodge = self._falling_dodge(s, row, direction)
        if dodge is not None:
            return self._action(dodge)
        threat = self._bomb_threat(s, direction)
        aligned = link is not None and direction == 0
        if aligned and (threat is None or threat > 1.4):
            if self._entry_danger(s, link):
                return 0
            return self._begin_climb(s, link)
        if threat is not None and (s['step'] >= self.cooldown or threat < 1.2):
            return self._start_jump(s, 'bomb')
        if not direction:
            if link is not None:
                return self._begin_climb(s, link)
            return 2
        if self.still == 7:
            return 2
        if self.still >= 10 and s['step'] >= self.cooldown:
            return self._start_jump(s, 'stuck')
        return self._action(direction)

    def act(self, observation):
        objects = observation['objects']
        step = observation['episode_step']
        if step < self.prev_step:
            self.reset()
        rows, links = self._layout(objects)
        bombs = self._track_bombs(objects, step)
        players = [o for o in objects if o['category'] == 'Player']
        bonus = next((o['value'] for o in objects if o['category'] == 'BonusPoints'), None)
        if not players:
            self.prev = None
            self.prev_step = step
            self.last_action = 0
            self.last_bonus = bonus
            self.jump = None
            self.climb = None
            self.runup = None
            self.flat = 0
            self.still = 0
            return 0
        p = max(players, key=lambda o: o['width'] * o['height'])
        x = p['x'] + p['width'] * 0.5
        foot = float(p['y'] + p['height'])
        dt = max(1, step - self.prev_step)
        dx = (x - self.prev[0]) / dt if self.prev is not None else 0.0
        dy = (foot - self.prev[1]) / dt if self.prev is not None else 0.0
        teleport = self.prev is not None and (abs(x - self.prev[0]) > 24 or abs(foot - self.prev[1]) > 20)
        new_bonus = bonus is not None and self.last_bonus is not None and bonus > self.last_bonus + 5
        if teleport or new_bonus:
            self.jump = None
            self.climb = None
            self.runup = None
            self.cooldown = step
            self.flat = 0
            self.still = 0
            dx = 0.0
            dy = 0.0
        if self.prev is not None and abs(dy) < 0.2:
            self.flat += 1
        else:
            self.flat = 0
        if self.prev is not None and abs(dx) + abs(dy) < 0.4 and self.last_action in (2, 3, 4):
            self.still += 1
        else:
            self.still = 0
        if self.jump is None and self.climb is None:
            if self.last_action in (3, 4) and abs(dy) < 0.5 and 0.5 <= abs(dx) <= 12:
                self.walk_samples.append(abs(dx))
                self.walk_samples = self.walk_samples[-17:]
                ordered = sorted(self.walk_samples)
                self.walk = self._clamp(ordered[len(ordered) // 2], 1.0, 10.0)
            if rows and self.flat >= 2:
                nearest = min(rows, key=lambda r: abs(r['y'] - foot + self.foot_offset))
                offset = foot - nearest['y']
                if abs(offset) <= 9:
                    self.foot_offset = 0.8 * self.foot_offset + 0.2 * offset
        s = {'x': x, 'y': float(p['y']), 'foot': foot, 'g': foot - self.foot_offset,
             'w': float(p['width']), 'h': float(p['height']), 'dx': dx, 'dy': dy,
             'step': step, 'rows': rows, 'links': links, 'bombs': bombs, 'bonus': bonus}
        action = self._decide(s, objects)
        self.prev = (x, foot)
        self.prev_step = step
        self.last_bonus = bonus
        self.last_action = int(action)
        return int(action)
