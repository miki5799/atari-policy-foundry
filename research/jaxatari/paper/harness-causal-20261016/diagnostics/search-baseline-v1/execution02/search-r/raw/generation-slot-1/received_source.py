class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.rows = []
        self.up = []
        self.ladders = []
        self.geometry_key = None
        self.level_gap = 24.0
        self.offset = 0.0
        self.offsets = []
        self.walk_speed = 4.0
        self.walk_samples = []
        self.climb_speed = 3.0
        self.jump_time = 8.0
        self.jump_height = 14.0
        self.jump_range = 0.0
        self.jump_samples = 0
        self.probed = False
        self.prev = None
        self.last_step = -1
        self.last_action = 0
        self.dx = 0.0
        self.dy = 0.0
        self.missing = 0
        self.stationary = 0
        self.jump = None
        self.climb = None
        self.recover_down = 0
        self.evade = None
        self.ladder_bias = 0.0
        self.failures = {}
        self.tracks = []
        self.flow = {}
        self.princess = None
        self.king = None
        self.player_height = 16.0
        self.player_width = 8.0

    def _sign(self, x):
        return 1 if x > 0 else (-1 if x < 0 else 0)

    def _median(self, values):
        z = sorted(values)
        return z[len(z) // 2]

    def _box(self, obj):
        w = float(obj['width'])
        h = float(obj['height'])
        return {'x': float(obj['x']) + w * 0.5,
                'y': float(obj['y']), 'f': float(obj['y']) + h,
                'w': w, 'h': h}

    def _done(self, action, player, step):
        self.prev = player
        self.last_step = step
        self.last_action = int(action)
        return int(action)

    def _nearest(self, foot):
        return min(range(len(self.rows)),
                   key=lambda i: abs(foot - self.rows[i]['y'] - self.offset))

    def _geometry(self, platforms, ladders):
        if not platforms:
            return
        pp = tuple(sorted((o['x'], o['y'], o['width'], o['height'])
                          for o in platforms if o['width'] > 0 and o['height'] > 0))
        ll = tuple(sorted((o['x'], o['y'], o['width'], o['height'])
                          for o in ladders if o['width'] > 0 and o['height'] > 0))
        key = (pp, ll)
        if key == self.geometry_key or not pp:
            return
        groups = []
        for x, y, w, h in sorted(pp, key=lambda q: (q[1], q[0])):
            if groups and abs(y - groups[-1]['y']) <= 2.0:
                g = groups[-1]
                g['sum'] += y * w
                g['weight'] += w
                g['y'] = g['sum'] / g['weight']
                g['spans'].append((float(x), float(x + w)))
            else:
                groups.append({'y': float(y), 'sum': float(y * w),
                               'weight': float(w),
                               'spans': [(float(x), float(x + w))]})
        rows = []
        for g in groups:
            spans = []
            for a, b in sorted(g['spans']):
                if spans and a <= spans[-1][1] + 1.0:
                    spans[-1][1] = max(spans[-1][1], b)
                else:
                    spans.append([a, b])
            gaps = [(spans[i][1], spans[i + 1][0])
                    for i in range(len(spans) - 1)
                    if spans[i + 1][0] - spans[i][1] > 2.0]
            rows.append({'y': g['y'], 'spans': spans, 'gaps': gaps})
        self.rows = rows
        if len(rows) > 1:
            self.level_gap = self._median([rows[i + 1]['y'] - rows[i]['y']
                                          for i in range(len(rows) - 1)])
        self.up = [[] for _ in rows]
        self.ladders = ll
        seen = set()
        for x, y, w, h in ll:
            xc = x + w * 0.5
            bottom = y + h
            pairs = []
            for i in range(len(rows) - 1):
                upper = rows[i]['y']
                lower = rows[i + 1]['y']
                if (y <= upper + 8.0 and bottom >= lower - 8.0
                        and h >= (lower - upper) * 0.4):
                    pairs.append((i, i + 1))
            if not pairs and len(rows) > 1:
                i = min(range(len(rows) - 1),
                        key=lambda j: abs(rows[j]['y'] - y)
                        + abs(rows[j + 1]['y'] - bottom))
                error = abs(rows[i]['y'] - y) + abs(rows[i + 1]['y'] - bottom)
                if error <= max(18.0, self.level_gap * 1.3):
                    pairs.append((i, i + 1))
            for upper, lower in pairs:
                edge_key = (round(xc, 1), round(rows[upper]['y'], 1),
                            round(rows[lower]['y'], 1))
                if edge_key in seen:
                    continue
                seen.add(edge_key)
                self.up[lower].append({'u': upper, 'l': lower,
                                       'x': float(xc), 'key': edge_key})
        self.geometry_key = key

    def _range(self):
        if self.jump_range > 0:
            return self.jump_range
        return max(14.0, self.walk_speed * self.jump_time * 0.85)

    def _gaps_between(self, row, a, b):
        lo, hi = min(a, b), max(a, b)
        return [(x, y) for x, y in self.rows[row]['gaps']
                if x < hi - 0.1 and y > lo + 0.1]

    def _supported(self, row, x, margin=1.0):
        return any(a + margin <= x <= b - margin
                   for a, b in self.rows[row]['spans'])

    def _can_step(self, row, player, direction):
        x = player['x'] + direction * self.walk_speed * 1.15
        if not self._supported(row, x, 1.0):
            return False
        k = self.king
        ground = self.rows[row]['y'] + self.offset
        if k and k['y'] < ground and k['f'] > ground - player['h']:
            if abs(x - k['x']) < (player['w'] + k['w']) * 0.5 + 1.0:
                return False
        return True

    def _horizontal_cost(self, row, a, b):
        cost = abs(a - b) / max(1.0, self.walk_speed)
        reach = self._range()
        for x, y in self._gaps_between(row, a, b):
            width = y - x
            cost += 8.0 + width * 0.3
            if width > reach * 0.9:
                cost += 40.0 + (width - reach * 0.9) * 3.0
        spans = self.rows[row]['spans']
        cost += max(0.0, spans[0][0] - min(a, b) - 2.0) * 2.0
        cost += max(0.0, max(a, b) - spans[-1][1] - 2.0) * 2.0
        k = self.king
        ground = self.rows[row]['y'] + self.offset
        if k and k['y'] < ground and k['f'] > ground - self.player_height:
            radius = (k['w'] + self.player_width) * 0.5 + 2.0
            if min(a, b) < k['x'] + radius and max(a, b) > k['x'] - radius:
                cost += 85.0
        return cost

    def _alignment_x(self, edge):
        n = self.failures.get(edge['key'], 0)
        shifts = (0.0, -self.walk_speed, self.walk_speed)
        return edge['x'] + self.ladder_bias + shifts[n % 3]

    def _plan(self, row, x):
        reachable = {row}
        pending = [row]
        while pending:
            r = pending.pop()
            for edge in self.up[r]:
                if edge['u'] not in reachable:
                    reachable.add(edge['u'])
                    pending.append(edge['u'])
        top = min(reachable)
        spans = self.rows[top]['spans']
        destination = self.princess['x'] if self.princess else 120.0
        destination = max(spans[0][0] + 3.0,
                          min(spans[-1][1] - 3.0, destination))
        memo = {}

        def solve(r, position):
            key = (r, round(position, 2))
            if key in memo:
                return memo[key]
            if r == top:
                result = (self._horizontal_cost(r, position, destination), None)
                memo[key] = result
                return result
            best = (1000000.0, None)
            for edge in self.up[r]:
                tail, ignored = solve(edge['u'], edge['x'])
                height = self.rows[r]['y'] - self.rows[edge['u']]['y']
                value = self._horizontal_cost(r, position, edge['x'])
                value += height / max(1.0, self.climb_speed) + 1.5 + tail
                value += min(70.0, self.failures.get(edge['key'], 0) * 10.0)
                if value < best[0]:
                    best = (value, edge)
            memo[key] = best
            return best

        cost, edge = solve(row, x)
        if edge is not None:
            return self._alignment_x(edge), edge, top
        return destination, None, top

    def _track_bombs(self, bombs, step):
        dt = max(1, step - self.last_step) if self.last_step >= 0 else 1
        current = []
        for obj in bombs:
            b = self._box(obj)
            b['cat'] = obj['category']
            current.append(b)
        candidates = []
        for i, b in enumerate(current):
            for j, old in enumerate(self.tracks):
                if b['cat'] != old['cat']:
                    continue
                ex = b['x'] - old['x'] - old['vx'] * dt
                ey = b['y'] - old['y'] - old['vy'] * dt
                error = ex * ex + ey * ey * 1.3
                if error < (24.0 * dt) ** 2:
                    candidates.append((error, i, j))
        matches = {}
        used = set()
        for error, i, j in sorted(candidates):
            if i not in matches and j not in used:
                matches[i] = j
                used.add(j)
        tracks = []
        for i, b in enumerate(current):
            if i in matches:
                old = self.tracks[matches[i]]
                mx = (b['x'] - old['x']) / dt
                my = (b['y'] - old['y']) / dt
                if abs(mx) <= 16.0 and abs(my) <= 24.0:
                    if old['age'] < 2 or mx * old['vx'] < 0:
                        b['vx'] = mx
                    else:
                        b['vx'] = mx * 0.8 + old['vx'] * 0.2
                    b['vy'] = my * 0.85 + old['vy'] * 0.15
                    b['age'] = old['age'] + 1
                else:
                    b.update(vx=0.0, vy=0.0, age=1)
            else:
                b.update(vx=0.0, vy=0.0, age=1)
            if self.rows:
                r = self._nearest(b['f'])
                ground = self.rows[r]['y'] + self.offset
                if abs(b['f'] - ground) < 10.0:
                    flow_key = round(self.rows[r]['y'], 1)
                    if b['age'] == 1:
                        b['vx'] = self.flow.get(flow_key, 0.0)
                    elif abs(b['vx']) > 0.4 and abs(b['vy']) < 1.5:
                        self.flow[flow_key] = b['vx']
            tracks.append(b)
        self.tracks = tracks

    def _threat(self, player, player_vx):
        horizon = max(2.2, min(5.0, self.jump_time * 0.46 + 0.25))
        enter_limit = max(1.6, min(3.0, self.jump_time * 0.29))
        best = None
        for b in self.tracks:
            dx = b['x'] - player['x']
            vx, vy = b['vx'], b['vy']
            if b['age'] < 2 and abs(vx) < 0.2:
                if abs(b['f'] - player['f']) < 13.0:
                    vx = -self._sign(dx) * max(2.0, self.walk_speed * 0.8)
            if abs(b['f'] - player['f']) < 10.0 and abs(vy) < 1.5:
                vy = 0.0
            rv = vx - player_vx
            radius = (player['w'] + b['w']) * 0.5 + 1.0
            t = None
            if abs(dx) <= radius + 0.5:
                t, enter = 0.0, 0.0
            elif dx * rv < 0 and abs(rv) > 0.1:
                t = -dx / rv
                enter = max(0.0, (abs(dx) - radius) / abs(rv))
            if t is not None and t <= horizon and enter <= enter_limit:
                by = b['y'] + vy * t
                if by <= player['f'] + 2.0 and by + b['h'] >= player['y'] - 1.0:
                    falling = vy > 1.2 and b['f'] < player['y'] + player['h'] * 0.65
                    candidate = {'enter': enter, 'time': t, 'bomb': b,
                                 'falling': falling, 'vx': vx, 'vy': vy}
                    if best is None or enter < best['enter']:
                        best = candidate
            if vy > 1.2 and b['y'] < player['f']:
                tf = max(0.0, (player['y'] - b['f']) / vy)
                if tf <= 2.5 and abs(dx + rv * tf) < radius + 1.0:
                    by = b['y'] + vy * tf
                    if by <= player['f'] and by + b['h'] >= player['y'] - 1.0:
                        candidate = {'enter': tf, 'time': tf, 'bomb': b,
                                     'falling': b['f'] < player['y'] + player['h'] * 0.65,
                                     'vx': vx, 'vy': vy}
                        if best is None or tf < best['enter']:
                            best = candidate
        return best

    def _running_direction(self):
        if self.last_action == 3 and self.dx > 0.25:
            return 1
        if self.last_action == 4 and self.dx < -0.25:
            return -1
        return 0

    def _start_jump(self, player, row, direction, step, reason):
        self.jump = {'start': step, 'x': player['x'], 'foot': player['f'],
                     'floor': self.rows[row]['y'], 'dir': direction,
                     'minimum': player['f'], 'air': False, 'still': 0,
                     'reason': reason}
        self.climb = None
        self.probed = True
        self.stationary = 0
        return 1

    def _jump_action(self, player, step):
        j = self.jump
        age = step - j['start']
        j['minimum'] = min(j['minimum'], player['f'])
        if player['f'] < j['foot'] - 1.5:
            j['air'] = True
        j['still'] = j['still'] + 1 if abs(self.dy) < 0.3 else 0
        r = self._nearest(player['f'])
        same = abs(player['f'] - j['foot']) <= 2.0 and self.dy >= -0.2
        other = (abs(player['f'] - self.rows[r]['y'] - self.offset) <= 2.5
                 and abs(self.rows[r]['y'] - j['floor']) > self.level_gap * 0.5
                 and j['still'] >= 2)
        if j['air'] and age >= 3 and (same or other):
            if same and not other:
                duration = max(4.0, min(16.0, float(age)))
                height = max(5.0, min(30.0, j['foot'] - j['minimum']))
                if self.jump_samples == 0:
                    self.jump_time = duration
                    self.jump_height = height
                else:
                    self.jump_time = self.jump_time * 0.7 + duration * 0.3
                    self.jump_height = self.jump_height * 0.7 + height * 0.3
                distance = abs(player['x'] - j['x'])
                if j['dir'] and 7.0 <= distance <= 72.0:
                    self.jump_range = (distance if self.jump_range <= 0
                                       else self.jump_range * 0.65 + distance * 0.35)
                self.jump_samples += 1
            self.jump = None
            return None
        if age >= 4 and not j['air']:
            self.jump = None
            return None
        if age > max(18.0, self.jump_time * 2.2):
            self.jump = None
            return None
        if age <= 1:
            return 1
        return 3 if j['dir'] > 0 else (4 if j['dir'] < 0 else 0)

    def _climb_action(self, player, step):
        c = self.climb
        age = step - c['start']
        progress = c['foot'] - player['f']
        c['idle'] = c['idle'] + 1 if abs(self.dy) < 0.3 else 0
        if progress > 1.0 and not c['moving']:
            c['moving'] = True
            difference = player['x'] - c['x']
            if abs(difference) <= 7.0:
                self.ladder_bias = max(-4.0, min(4.0,
                    self.ladder_bias * 0.7 + difference * 0.3))
            self.failures[c['key']] = 0
        target = c['hi'] + self.offset
        if (c['moving'] and player['f'] <= target + 1.0
                or c['moving'] and c['idle'] >= 2 and abs(player['f'] - target) <= 7.0):
            self.climb = None
            return None
        if not c['moving'] and age >= 4:
            self.failures[c['key']] = self.failures.get(c['key'], 0) + 1
            self.climb = None
            n = self.failures[c['key']]
            shifts = (0.0, -self.walk_speed, self.walk_speed)
            aim = c['x'] + self.ladder_bias + shifts[n % 3]
            direction = self._sign(aim - player['x'])
            if not direction:
                direction = -1 if n % 2 else 1
            return 3 if direction > 0 else 4
        if c['moving'] and (c['idle'] >= 5 or age > 40):
            self.climb = None
            if abs(player['f'] - target) <= 10.0:
                return None
            self.failures[c['key']] = self.failures.get(c['key'], 0) + 2
            self.recover_down = 3
            return 5
        return 2

    def _basic(self, objects, step):
        players = [o for o in objects if o['category'] == 'Player']
        if not players:
            return 0
        p = self._box(players[0])
        for obj in objects:
            if obj['category'] in ('Bomb', 'MagicBomb'):
                b = self._box(obj)
                if abs(b['f'] - p['f']) < 11 and abs(b['x'] - p['x']) < 18:
                    return 1
        ladders = [o for o in objects if o['category'] == 'Ladder'
                   and o['y'] < p['f'] - 7
                   and o['y'] + o['height'] >= p['f'] - 13]
        if ladders:
            l = min(ladders, key=lambda o:
                    abs(o['y'] + o['height'] - p['f']) * 2
                    + abs(o['x'] + o['width'] * 0.5 - p['x']))
            dx = l['x'] + l['width'] * 0.5 - p['x']
            return (3 if dx > 0 else 4) if abs(dx) > 3 else 2
        return 2

    def _act(self, observation):
        step = int(observation['episode_step'])
        if step < self.last_step:
            self.reset()
        objects = observation['objects']
        platforms, ladders, bombs, players = [], [], [], []
        self.king = None
        for obj in objects:
            category = obj['category']
            if category == 'Platform':
                platforms.append(obj)
            elif category == 'Ladder':
                ladders.append(obj)
            elif category in ('Bomb', 'MagicBomb'):
                bombs.append(obj)
            elif category == 'Player':
                players.append(obj)
            elif category == 'Princess':
                self.princess = self._box(obj)
            elif category == 'Kong':
                self.king = self._box(obj)
        self._geometry(platforms, ladders)
        self._track_bombs(bombs, step)
        if not players:
            self.missing += 1
            if self.missing > 3:
                self.jump = None
                self.climb = None
                self.evade = None
            return self._done(0, None, step)
        p = self._box(players[0])
        self.player_width, self.player_height = p['w'], p['h']
        dt = max(1, step - self.last_step)
        if self.prev is not None:
            self.dx = (p['x'] - self.prev['x']) / dt
            self.dy = (p['f'] - self.prev['f']) / dt
            if abs(self.dx) + abs(self.dy) < 0.2:
                self.stationary += dt
            else:
                self.stationary = 0
            if (abs(p['f'] - self.prev['f']) > 26.0
                    or abs(p['x'] - self.prev['x']) > 32.0):
                self.jump = None
                self.climb = None
                self.evade = None
                self.recover_down = 0
                self.stationary = 0
                self.dx = self.dy = 0.0
        else:
            self.dx = self.dy = 0.0
            self.stationary = 0
        self.missing = 0
        if not self.rows:
            return self._done(self._basic(objects, step), p, step)
        if (self.prev is not None and self.jump is None and self.climb is None
                and self.last_action in (3, 4) and abs(self.dy) < 0.3
                and 0.5 <= abs(self.dx) <= 10.0
                and self._sign(self.dx) == (1 if self.last_action == 3 else -1)):
            self.walk_samples.append(abs(self.dx))
            self.walk_samples = self.walk_samples[-15:]
            self.walk_speed = max(1.0, min(10.0, self._median(self.walk_samples)))
        if self.climb is not None and self.last_action == 2 and -10.0 <= self.dy < -0.4:
            self.climb_speed = self.climb_speed * 0.7 + abs(self.dy) * 0.3
        if not self.offsets:
            r0 = min(range(len(self.rows)), key=lambda i: abs(p['f'] - self.rows[i]['y']))
            diff = p['f'] - self.rows[r0]['y']
            if abs(diff) <= self.level_gap * 0.49:
                self.offset = diff
                self.offsets.append(diff)
        elif (self.jump is None and self.climb is None and abs(self.dy) < 0.25
              and self.last_action in (0, 3, 4)):
            r0 = self._nearest(p['f'])
            diff = p['f'] - self.rows[r0]['y']
            if abs(diff - self.offset) <= 3.0:
                self.offsets.append(diff)
                self.offsets = self.offsets[-9:]
                self.offset = self._median(self.offsets)
        if self.jump is not None:
            action = self._jump_action(p, step)
            if action is not None:
                return self._done(action, p, step)
        if self.climb is not None:
            action = self._climb_action(p, step)
            if action is not None:
                return self._done(action, p, step)
        if self.recover_down > 0:
            self.recover_down -= 1
            return self._done(5, p, step)
        row = self._nearest(p['f'])
        ground_error = abs(p['f'] - self.rows[row]['y'] - self.offset)
        if ground_error > max(7.0, self.level_gap * 0.30) and abs(self.dy) > 0.3:
            action = self.last_action if self.last_action in (2, 3, 4) else 0
            return self._done(action, p, step)
        is_top = row == 0
        if self.evade is not None:
            direction, until = self.evade
            if step < until and self._can_step(row, p, direction):
                return self._done(3 if direction > 0 else 4, p, step)
            self.evade = None
        target, edge, top = self._plan(row, p['x'])
        tolerance = max(2.0, min(3.0, self.walk_speed * 0.55 + 0.7)) if edge else 1.8
        delta = target - p['x']
        direction = self._sign(delta) if abs(delta) > tolerance else 0
        wanted = (3 if direction > 0 else 4) if direction else 2
        running = self._running_direction()
        threat = self._threat(p, direction * self.walk_speed)
        if threat is not None and threat['falling']:
            away = self._sign(p['x'] - threat['bomb']['x'])
            if not away:
                away = direction if direction else (1 if p['x'] < 80 else -1)
            if self._can_step(row, p, away):
                self.evade = (away, step + 2)
                return self._done(3 if away > 0 else 4, p, step)
        gap = None
        if direction:
            gaps = self._gaps_between(row, p['x'], target)
            if gaps:
                gap = min(gaps, key=lambda g: g[0]) if direction > 0 else max(gaps, key=lambda g: g[1])
        if gap is not None and not is_top:
            a, b = gap
            distance = a - p['x'] if direction > 0 else p['x'] - b
            safe_range = self._range() * 0.88
            launch = max(2.0, min(7.0, (safe_range - (b - a)) * 0.45))
            threshold = max(self.walk_speed + 1.0, launch)
            if distance <= threshold:
                if running == direction:
                    return self._done(self._start_jump(p, row, direction, step, 'gap'), p, step)
                if distance > self.walk_speed + 1.0:
                    return self._done(wanted, p, step)
                if self._can_step(row, p, -direction):
                    return self._done(4 if direction > 0 else 3, p, step)
                return self._done(self._start_jump(p, row, running, step, 'gap'), p, step)
        if threat is not None:
            if is_top:
                away = self._sign(p['x'] - threat['bomb']['x'])
                if away and self._can_step(row, p, away):
                    self.evade = (away, step + 2)
                    return self._done(3 if away > 0 else 4, p, step)
            elif not (wanted == 2 and edge is not None and threat['enter'] > 1.6):
                landing = p['x'] + running * self._range()
                if running and not self._supported(row, landing, 1.5) and threat['enter'] > 1.0:
                    if self._can_step(row, p, -running):
                        self.evade = (-running, step + 2)
                        return self._done(4 if running > 0 else 3, p, step)
                return self._done(self._start_jump(p, row, running, step, 'bomb'), p, step)
        if wanted == 2 and edge is not None:
            self.climb = {'start': step, 'foot': p['f'], 'x': edge['x'],
                          'hi': self.rows[edge['u']]['y'], 'key': edge['key'],
                          'moving': False, 'idle': 0}
            return self._done(2, p, step)
        if (not self.probed and not is_top and direction and running == direction
                and abs(target - p['x']) > self._range() + 6.0):
            endpoint = p['x'] + direction * self._range()
            clear = self._supported(row, endpoint, 4.0)
            clear = clear and not self._gaps_between(row, p['x'], endpoint)
            if clear:
                for b in self.tracks:
                    if (abs(b['f'] - p['f']) < self.level_gap * 0.7
                            and min(p['x'], endpoint) - 30 < b['x'] < max(p['x'], endpoint) + 30):
                        clear = False
                        break
            if clear:
                return self._done(self._start_jump(p, row, direction, step, 'probe'), p, step)
        if self.stationary > 28 and not is_top and wanted != 2:
            return self._done(self._start_jump(p, row, 0, step, 'unstick'), p, step)
        return self._done(wanted, p, step)

    def act(self, observation):
        try:
            return int(self._act(observation))
        except Exception:
            self.jump = None
            self.climb = None
            self.evade = None
            self.prev = None
            step = int(observation.get('episode_step', 0))
            action = self._basic(observation.get('objects', []), step)
            self.last_step = step
            self.last_action = int(action)
            return int(action)
