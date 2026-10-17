class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.step = -1
        self.p = None
        self.prev_p = None
        self.last_action = 0
        self.dx = self.dy = self.last_dy = 0.0
        self.speed = 4.0
        self.climb_speed = 4.0
        self.gravity = 1.6
        self.last_fire = -100
        self.jump = None
        self.jump_duration = 9.0
        self.jump_height = 20.0
        self.offset = 0.0
        self.floor_y = None
        self.row = 0
        self.airborne = False
        self.climbing = False
        self.climb_wait = 0
        self.rows = []
        self.platforms = []
        self.ladders = []
        self.links = []
        self.link_map = {}
        self.by_bottom = {}
        self.map_sig = None
        self.candidate = None
        self.candidate_count = 0
        self.active = None
        self.bad = {}
        self.last_link = None
        self.tracks = []
        self.bombs = []
        self.missing = 0
        self.idle = 0
        self.horizontal_stuck = 0
        self.score = None
        self.lives = None
        self.goal_x = 80.0
        self.goal_foot = 0.0
        self.goal_row = 0
        self.goal_wait = 0
        self.nav_x = 80.0

    def _mark_bad(self, key):
        count, until = self.bad.get(key, (0.0, 0))
        self.bad[key] = (min(8.0, count + 1.0), self.step + 100)

    def _build(self, sig):
        self.platforms = [(x, y, w, h) for c, x, y, w, h in sig if c == 'Platform']
        self.ladders = [(x, y, w, h) for c, x, y, w, h in sig if c == 'Ladder']
        rows = []
        for x, y, w, h in sorted(self.platforms, key=lambda z: z[1]):
            if rows and abs(y - rows[-1]['y']) <= 4:
                r = rows[-1]
                r['y'] = (r['y'] * r['n'] + y) / (r['n'] + 1)
                r['n'] += 1
                r['segments'].append((max(0, x), min(160, x + w)))
            else:
                rows.append({'y': float(y), 'n': 1, 'segments': [(max(0, x), min(160, x + w))]})
        if len(rows) < 2:
            endpoints = sorted(set(q for x, y, w, h in self.ladders for q in (y, y + h)))
            for y in endpoints:
                if not any(abs(y - r['y']) < 11 for r in rows):
                    rows.append({'y': float(y), 'n': 1, 'segments': [(0, 160)]})
        rows.sort(key=lambda r: r['y'])
        for r in rows:
            r['y'] = int(round(r['y']))
            merged = []
            for a, b in sorted(r['segments']):
                if b <= a:
                    continue
                if merged and a <= merged[-1][1] + 3:
                    merged[-1] = (merged[-1][0], max(b, merged[-1][1]))
                else:
                    merged.append((a, b))
            r['segments'] = merged or [(0, 160)]
        links = []
        seen = set()
        for x, y, w, h in self.ladders:
            best = None
            for a in range(len(rows)):
                for b in range(a + 1, len(rows)):
                    e1 = abs(rows[a]['y'] - y)
                    e2 = abs(rows[b]['y'] - (y + h))
                    if e1 > 32 or e2 > 32:
                        continue
                    err = e1 + e2 + 0.03 * abs(rows[b]['y'] - rows[a]['y'] - h)
                    if best is None or err < best[0]:
                        best = (err, a, b)
            if best is None:
                continue
            _, a, b = best
            cx = x + w * 0.5
            for j in range(a, b):
                top = rows[j]['y']
                bot = rows[j + 1]['y']
                if bot - top < 9:
                    continue
                key = (round(cx, 1), top, bot)
                if key in seen:
                    continue
                seen.add(key)
                links.append({'x': cx, 'top': top, 'bot': bot, 'a': j, 'b': j + 1, 'key': key})
        self.rows = rows
        self.links = links
        self.link_map = {l['key']: l for l in links}
        self.by_bottom = {i: [] for i in range(len(rows))}
        for l in links:
            self.by_bottom[l['b']].append(l)
        if self.active is not None and self.active['key'] not in self.link_map:
            self.active = None
        self.map_sig = sig
        self.candidate = None
        self.candidate_count = 0

    def _track_bombs(self, objects):
        current = []
        for o in objects:
            if o['category'] in ('Bomb', 'MagicBomb') and o['width'] > 0 and o['height'] > 0:
                current.append({'x': o['x'] + o['width'] * 0.5,
                                'y': o['y'] + o['height'] * 0.5,
                                'w': o['width'], 'h': o['height'],
                                'cat': o['category'], 'vx': 0.0, 'vy': 0.0, 'age': 1})
        pairs = []
        for i, n in enumerate(current):
            for j, old in enumerate(self.tracks):
                if n['cat'] != old['cat']:
                    continue
                if abs(n['x'] - old['x']) > 30 or abs(n['y'] - old['y']) > 35:
                    continue
                ex = n['x'] - old['x'] - old['vx']
                ey = n['y'] - old['y'] - old['vy']
                cost = ex * ex + ey * ey
                if cost < 1100:
                    pairs.append((cost, i, j))
        pairs.sort()
        used_n, used_o = set(), set()
        for cost, i, j in pairs:
            if i in used_n or j in used_o:
                continue
            used_n.add(i)
            used_o.add(j)
            n, old = current[i], self.tracks[j]
            vx, vy = n['x'] - old['x'], n['y'] - old['y']
            if old['age'] < 2 or vx * old['vx'] < -0.2:
                n['vx'] = vx
            else:
                n['vx'] = 0.75 * vx + 0.25 * old['vx']
            if old['age'] < 2 or vy * old['vy'] < -0.2:
                n['vy'] = vy
            else:
                n['vy'] = 0.75 * vy + 0.25 * old['vy']
            n['age'] = old['age'] + 1
        self.tracks = current
        self.bombs = current

    def _walk(self, row, start, end):
        distance = abs(end - start)
        cost = distance / max(1.0, self.speed)
        if not self.rows or distance < 1:
            return cost
        lo, hi = sorted((start, end))
        cursor = lo
        gaps = []
        for a, b in self.rows[row]['segments']:
            a, b = max(lo, a), min(hi, b)
            if b <= a:
                continue
            if a > cursor:
                gaps.append(a - cursor)
            cursor = max(cursor, b)
        if cursor < hi:
            gaps.append(hi - cursor)
        jump_range = max(24.0, self.speed * max(4.0, self.jump_duration - 2.0))
        for gap in gaps:
            if gap > 3:
                cost += 3.0 + gap / max(1.0, self.speed * 0.6)
                if gap > jump_range:
                    cost += 80.0 + (gap - jump_range) * 6.0
        return cost

    def _terminal(self, row, x):
        cost = self._walk(row, x, self.goal_x)
        if row != self.goal_row:
            cost += 900.0 + 12.0 * abs(self.rows[row]['y'] - self.rows[self.goal_row]['y'])
        return cost

    def _choose(self):
        if not self.rows:
            return None
        tails = {}
        for row in range(len(self.rows)):
            for l in self.by_bottom.get(row, ()):
                upper = l['a']
                future = self._terminal(upper, l['x'])
                for nxt in self.by_bottom.get(upper, ()):
                    future = min(future, self._walk(upper, l['x'], nxt['x']) + tails.get(nxt['key'], 100000.0))
                count, until = self.bad.get(l['key'], (0.0, 0))
                penalty = 25.0 * count + (130.0 if until > self.step else 0.0)
                tails[l['key']] = future + (l['bot'] - l['top']) / max(1.0, self.climb_speed) + 2.0 + penalty
        best = None
        best_cost = self._terminal(self.row, self.p['x'])
        for l in self.by_bottom.get(self.row, ()):
            cost = self._walk(self.row, self.p['x'], l['x']) + tails[l['key']]
            lo, hi = sorted((self.p['x'], l['x']))
            for b in self.bombs:
                bf = b['y'] + b['h'] * 0.5
                if lo - 8 <= b['x'] <= hi + 8 and abs(bf - (l['bot'] + self.offset)) < 17:
                    cost += 3.0
                if abs(b['x'] - l['x']) < 18 and abs(bf - l['top']) < 20:
                    cost += 7.0
            if cost < best_cost:
                best_cost, best = cost, l
        return best

    def _can_jump(self):
        return not self.airborne and self.step - self.last_fire >= 5

    def _navigation(self):
        p = self.p
        self.climbing = False
        tolerance = max(1.5, self.speed * 0.52)
        for iteration in range(3):
            if self.active is None:
                l = self._choose() if self.rows else None
                if l is not None:
                    self.active = {'key': l['key'], 'phase': 'approach', 'start': self.step,
                                   'best': p['foot'], 'still': 0, 'nudges': 0,
                                   'entered': False, 'gap_tried': False, 'seen': -1}
                    self.goal_wait = 0
                else:
                    anchor = p['foot'] - self.offset
                    raw = []
                    if not self.rows or self.row != self.goal_row or self.goal_foot < p['top'] - 3:
                        for x, y, w, h in self.ladders:
                            if abs(y + h - anchor) < 25 and y < anchor - 10:
                                raw.append((abs(x + w * 0.5 - p['x']) + abs(y + h - anchor) * 2,
                                            x + w * 0.5))
                    if raw:
                        target = min(raw)[1]
                        if self.idle > 8:
                            target += (-self.speed, 0.0, self.speed)[(self.idle // 5) % 3]
                        self.nav_x = max(4.0, min(156.0, target))
                        d = self.nav_x - p['x']
                        if abs(d) > tolerance:
                            return 3 if d > 0 else 4
                        if self.idle > 15 and self._can_jump():
                            return 1
                        return 2
                    self.nav_x = max(4.0, min(156.0, self.goal_x))
                    d = self.nav_x - p['x']
                    if abs(d) > tolerance:
                        self.goal_wait = 0
                        return 3 if d > 0 else 4
                    self.goal_wait += 1
                    if self.goal_wait % 14 == 6 and self._can_jump():
                        return 1
                    if self.goal_wait > 42 and self.goal_wait % 24 == 0:
                        return 3 if (self.goal_wait // 24) % 2 else 4
                    return 2
            a = self.active
            l = self.link_map.get(a['key'])
            if l is None:
                self.active = None
                continue
            self.nav_x = l['x']
            anchor = p['foot'] - self.offset
            if a['seen'] != self.step:
                a['seen'] = self.step
                a['best'] = min(a['best'], p['foot'])
                if a['phase'] == 'climb' and self.last_action == 2:
                    if self.dy < -0.5:
                        a['still'] = 0
                        if anchor < l['bot'] - 4:
                            a['entered'] = True
                    elif abs(self.dy) < 0.65:
                        a['still'] += 1
            if a['phase'] == 'retreat':
                if anchor >= l['bot'] - 3 or self.step - a['retreat_start'] > 35:
                    self.floor_y = l['bot']
                    self.row = l['b']
                    self.active = None
                    continue
                self.climbing = True
                return 5
            climbed = a['entered'] or a['best'] < l['bot'] + self.offset - 8
            if climbed and (anchor <= l['top'] + 2 or (a['still'] >= 2 and abs(anchor - l['top']) <= 10)):
                self.floor_y = l['top']
                self.row = l['a']
                correction = p['foot'] - l['top']
                if abs(correction) <= 9 and a['still'] >= 2:
                    self.offset = correction
                count, until = self.bad.get(l['key'], (0.0, 0))
                if count:
                    self.bad[l['key']] = (max(0.0, count - 0.3), 0)
                self.last_link = (l['key'], self.step)
                self.active = None
                self.climb_wait = 0
                continue
            limit = max(110.0, 55.0 + 6.0 * (l['bot'] - l['top']) / max(1.0, self.climb_speed))
            if anchor > l['bot'] + 15 or self.step - a['start'] > limit:
                self._mark_bad(l['key'])
                if climbed and anchor < l['bot'] - 8:
                    a['phase'] = 'retreat'
                    a['retreat_start'] = self.step
                    self.climbing = True
                    return 5
                self.active = None
                continue
            if a['phase'] == 'approach':
                d = l['x'] - p['x']
                if abs(d) > tolerance:
                    return 3 if d > 0 else 4
                a['phase'] = 'climb'
                a['still'] = 0
            if abs(p['x'] - l['x']) > 15 and anchor >= l['bot'] - 8:
                a['phase'] = 'approach'
                continue
            self.climbing = True
            if a['still'] >= 4:
                if climbed and anchor < l['bot'] - 10:
                    if not a['gap_tried'] and self._can_jump():
                        a['gap_tried'] = True
                        a['still'] = 0
                        return 1
                    if a['gap_tried'] and not self.airborne:
                        self._mark_bad(l['key'])
                        a['phase'] = 'retreat'
                        a['retreat_start'] = self.step
                        return 5
                else:
                    if a['nudges'] >= 8:
                        self._mark_bad(l['key'])
                        self.active = None
                        self.climbing = False
                        continue
                    sequence = (-1, -1, 1, 1, 1, 1, -1, -1)
                    direction = sequence[a['nudges']]
                    a['nudges'] += 1
                    a['still'] = 0
                    self.climbing = False
                    return 3 if direction > 0 else 4
            return 2
        self.climbing = False
        return 2

    def _risk(self, action):
        if not self.bombs:
            return 99.0, None
        p = self.p
        vx = self.speed if action == 3 else -self.speed if action == 4 else 0.0
        vy = 0.0
        on_ladder = self.climbing and action in (2, 5)
        if on_ladder:
            moving = True
            if action == 2 and self.active is not None:
                moving = self.active['entered'] or self.active['still'] < 2
            vy = (-self.climb_speed if action == 2 else self.climb_speed) if moving else 0.0
        elif self.airborne:
            vy = self.dy
        for half in range(1, 11):
            t = half * 0.5
            px = p['x'] + vx * t
            foot = p['foot'] + vy * t
            if self.airborne and not on_ladder:
                foot += 0.5 * self.gravity * t * t
                if self.floor_y is not None and p['foot'] <= self.floor_y + self.offset + 7:
                    foot = min(foot, self.floor_y + self.offset)
            for b in self.bombs:
                bx, by = b['x'] + b['vx'] * t, b['y'] + b['vy'] * t
                if abs(px - bx) > (p['w'] + b['w']) * 0.5 + 1.3:
                    continue
                if by + b['h'] * 0.5 >= foot - p['h'] - 0.8 and by - b['h'] * 0.5 <= foot + 0.8:
                    return t, b
        return 99.0, None

    def _escape(self, preferred, bomb):
        best_action = preferred
        best_score = -100000.0
        for action in (preferred, 3, 4, 0):
            if action not in (0, 2, 3, 4, 5):
                continue
            danger, other = self._risk(action)
            vx = self.speed if action == 3 else -self.speed if action == 4 else 0.0
            px = self.p['x'] + vx * 2.0
            score = min(7.0, danger) * 10.0
            score += 1.5 if action == preferred else 0.0
            score -= abs(px - self.nav_x) * 0.025
            if px < self.p['w'] * 0.5 + 1 or px > 159 - self.p['w'] * 0.5:
                score -= 30.0
            if bomb is not None:
                bx = bomb['x'] + bomb['vx'] * 2.0
                score += 0.25 * (abs(px - bx) - abs(self.p['x'] - bx))
            if score > best_score:
                best_score, best_action = score, action
        return best_action

    def _avoid(self, action):
        if action == 1 or not self.bombs:
            self.climb_wait = 0
            return action
        danger, bomb = self._risk(action)
        if self.climbing and action in (2, 5):
            if danger > 3.5:
                self.climb_wait = 0
                return action
            hold, _ = self._risk(0)
            if hold > danger + 1.0 and self.climb_wait < 20:
                self.climb_wait += 1
                return 0
            if self.active is not None:
                l = self.link_map.get(self.active['key'])
                if l is not None:
                    anchor = self.p['foot'] - self.offset
                    other = 5 if action == 2 else 2
                    permitted = anchor < l['bot'] - 5 if other == 5 else anchor > l['top'] + 4
                    if permitted:
                        retreat, _ = self._risk(other)
                        if retreat > danger + 1.0:
                            self.climb_wait = 0
                            return other
                    if anchor > l['bot'] - 10 and self._can_jump():
                        self.climb_wait = 0
                        return 1
            return action
        self.climb_wait = 0
        if danger <= 3.5:
            falling = bomb is not None and bomb['vy'] > 1.2 and bomb['y'] < self.p['foot'] - self.p['h'] * 0.35
            if falling:
                return self._escape(action, bomb)
            if self._can_jump():
                return 1
            if danger <= 1.5:
                return self._escape(action, bomb)
        return action

    def _gap_ahead(self, action):
        if action not in (3, 4) or not self.rows or not self._can_jump():
            return False
        x = self.p['x']
        segments = self.rows[self.row]['segments']
        for i, (a, b) in enumerate(segments):
            if a - 3 <= x <= b + 3:
                if action == 3 and self.nav_x > b + 3:
                    gap = segments[i + 1][0] - b if i + 1 < len(segments) else 30.0
                    return gap > 3 and b - x <= max(6.0, self.speed * 1.5)
                if action == 4 and self.nav_x < a - 3:
                    gap = a - segments[i - 1][1] if i else 30.0
                    return gap > 3 and x - a <= max(6.0, self.speed * 1.5)
        return False

    def _emit(self, action, p):
        action = int(action)
        if action < 0 or action > 5:
            action = 0
        if action == 1:
            if p is not None and self.jump is None and self.step - self.last_fire >= 3:
                self.jump = {'start': self.step, 'base': p['foot'], 'peak': 0.0, 'rose': False}
            self.last_fire = self.step
        self.prev_p = p
        self.last_action = action
        self.last_dy = self.dy if p is not None else 0.0
        return action

    def act(self, observation):
        step = int(observation['episode_step'])
        if step < self.step:
            self.reset()
        self.step = step
        objects = observation['objects']
        player = None
        princess = None
        current_score = None
        current_lives = None
        static = []
        for o in objects:
            c = o['category']
            if c == 'Player' and o['width'] > 0 and o['height'] > 0:
                player = o
            elif c == 'Princess':
                princess = o
            elif c == 'PlayerScore':
                current_score = o['value']
            elif c == 'Lives':
                current_lives = o['value']
            elif c in ('Platform', 'Ladder') and o['width'] > 0 and o['height'] > 0:
                static.append((c, o['x'], o['y'], o['width'], o['height']))
        death = current_lives is not None and self.lives is not None and current_lives < self.lives
        if current_lives is not None:
            self.lives = current_lives
        if current_score is not None:
            self.score = current_score
        if death:
            if self.active is not None:
                self._mark_bad(self.active['key'])
            elif self.last_link is not None and step - self.last_link[1] < 12:
                self._mark_bad(self.last_link[0])
        sig = tuple(sorted(static))
        if sig:
            if self.map_sig is None:
                self._build(sig)
            elif sig != self.map_sig:
                if sig == self.candidate:
                    self.candidate_count += 1
                else:
                    self.candidate = sig
                    self.candidate_count = 1
                if self.candidate_count >= 2:
                    self._build(sig)
            else:
                self.candidate = None
                self.candidate_count = 0
        self._track_bombs(objects)
        if princess is not None:
            self.goal_x = princess['x'] + princess['width'] * 0.5
            self.goal_foot = princess['y'] + princess['height']
        if player is None:
            self.missing += 1
            self.dx = self.dy = 0.0
            if self.missing >= 2 or death:
                self.active = None
                self.jump = None
                self.floor_y = None
                self.goal_wait = 0
            return self._emit(1 if step % 8 in (0, 1) else 0, None)
        p = {'x': player['x'] + player['width'] * 0.5,
             'top': float(player['y']), 'foot': float(player['y'] + player['height']),
             'w': float(player['width']), 'h': float(player['height'])}
        self.p = p
        previous = self.prev_p
        self.dx = p['x'] - previous['x'] if previous is not None else 0.0
        self.dy = p['foot'] - previous['foot'] if previous is not None else 0.0
        teleport = previous is not None and (abs(self.dx) > 36 or abs(self.dy) > 42)
        if teleport or death or self.missing >= 2:
            self.active = None
            self.jump = None
            self.floor_y = None
            self.idle = 0
            self.horizontal_stuck = 0
            self.goal_wait = 0
            self.climb_wait = 0
            self.dx = self.dy = 0.0
            previous = None
        self.missing = 0
        if previous is not None:
            if self.last_action in (3, 4) and 0.5 < abs(self.dx) < 13 and abs(self.dy) < 6:
                self.speed = max(1.0, min(9.0, 0.82 * self.speed + 0.18 * abs(self.dx)))
            if self.last_action == 2 and -10 < self.dy < -0.5 and self.active is not None:
                self.climb_speed = max(1.0, min(8.0, 0.82 * self.climb_speed + 0.18 * abs(self.dy)))
            if abs(self.dx) + abs(self.dy) < 0.6:
                self.idle += 1
            else:
                self.idle = 0
            if self.last_action in (3, 4) and abs(self.dx) < 0.6:
                self.horizontal_stuck += 1
            else:
                self.horizontal_stuck = 0
        if self.rows:
            self.goal_row = min(range(len(self.rows)), key=lambda i: abs(self.rows[i]['y'] - self.goal_foot))
            if self.floor_y is None:
                nearest = min(range(len(self.rows)), key=lambda i: abs(self.rows[i]['y'] - p['foot']))
                self.floor_y = self.rows[nearest]['y']
                difference = p['foot'] - self.floor_y
                if abs(difference) <= 10:
                    self.offset = difference
            self.row = min(range(len(self.rows)), key=lambda i: abs(self.rows[i]['y'] - self.floor_y))
            self.floor_y = self.rows[self.row]['y']
        if self.jump is not None:
            j = self.jump
            age = step - j['start']
            j['peak'] = max(j['peak'], j['base'] - p['foot'])
            if j['peak'] > 2:
                j['rose'] = True
            if j['rose'] and previous is not None and self.last_action not in (2, 5):
                acceleration = self.dy - self.last_dy
                if 0.2 < acceleration < 4.5:
                    self.gravity = 0.9 * self.gravity + 0.1 * acceleration
            landed = j['rose'] and age >= 3 and p['foot'] >= j['base'] - 2 and self.dy >= -0.4
            if j['rose'] and age >= 3 and abs(self.dy) < 0.4 and self.rows:
                near = min(abs(p['foot'] - self.offset - r['y']) for r in self.rows)
                if near <= 3:
                    landed = True
            if landed:
                self.jump_duration = 0.8 * self.jump_duration + 0.2 * max(4, min(20, age))
                self.jump_height = 0.8 * self.jump_height + 0.2 * max(8.0, j['peak'])
                self.jump = None
            elif age > 25 or (not j['rose'] and age >= 4):
                self.jump = None
        self.airborne = self.jump is not None and self.jump['rose']
        climbing_now = self.active is not None and self.active['phase'] in ('climb', 'retreat')
        if self.rows and not self.airborne and not climbing_now:
            anchor = p['foot'] - self.offset
            nearest = min(range(len(self.rows)), key=lambda i: abs(self.rows[i]['y'] - anchor))
            near_y = self.rows[nearest]['y']
            if abs(anchor - near_y) <= 9 and abs(self.dy) < 1.5:
                self.row = nearest
                self.floor_y = near_y
                difference = p['foot'] - near_y
                if abs(difference) <= 10:
                    self.offset = 0.85 * self.offset + 0.15 * difference
            elif anchor > self.floor_y + 12:
                below = [i for i, r in enumerate(self.rows) if r['y'] >= anchor - 6]
                if below:
                    self.row = min(below, key=lambda i: abs(self.rows[i]['y'] - anchor))
                    self.floor_y = self.rows[self.row]['y']
            if p['foot'] - self.offset < self.floor_y - 7 or p['foot'] - self.offset > self.floor_y + 9:
                self.airborne = True
        action = self._navigation()
        if action in (3, 4) and self._can_jump():
            if self._gap_ahead(action) or self.horizontal_stuck >= 3:
                action = 1
                self.horizontal_stuck = 0
        action = self._avoid(action)
        return self._emit(action, p)
