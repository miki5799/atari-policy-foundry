import heapq


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.time = -1
        self.prev = None
        self.last_action = 0
        self.last_active = None
        self.face = 1
        self.speed = 3.0
        self.climb_speed = 3.0
        self.offset = 0.0
        self.signature = None
        self.rows = []
        self.edges = []
        self.edge_map = {}
        self.raw_ladders = []
        self.active = None
        self.align = {}
        self.blocked = {}
        self.row_lock = None
        self.currow = -1
        self.target_x = 80.0
        self.target_row = -1
        self.on_floor = False
        self.jump = None
        self.jump_height = 16.0
        self.jump_duration = 10.0
        self.jump_auto = 1.0
        self.last_fire = -100
        self.tracks = []
        self.still = 0
        self.goal_wait = 0
        self.lives = None
        self.deathzones = []
        self.princess = None
        self.kong = None

    def act(self, observation):
        try:
            return int(self._act(observation))
        except Exception:
            self.active = None
            self.jump = None
            self.prev = None
            return self._emergency(observation)

    def _emergency(self, observation):
        objects = observation.get('objects', [])
        players = [o for o in objects if o['category'] == 'Player']
        if not players:
            return 1
        p = players[0]
        x = p['x'] + p['width'] * 0.5
        feet = p['y'] + p['height']
        for b in objects:
            if b['category'] in ('Bomb', 'MagicBomb'):
                if abs(b['x'] + b['width'] * 0.5 - x) < 18 and b['y'] < feet + 3 and b['y'] + b['height'] > p['y']:
                    return 1
        ladders = [o for o in objects if o['category'] == 'Ladder' and o['y'] < feet - 5]
        if ladders:
            l = min(ladders, key=lambda z: abs(z['y'] + z['height'] - feet) * 2 + abs(z['x'] + z['width'] * 0.5 - x))
            tx = l['x'] + l['width'] * 0.5
            if abs(tx - x) < 3:
                return 2
            return 3 if tx > x else 4
        return 2

    def _surface(self, index, x):
        row = self.rows[index]
        best = None
        best_distance = 1e9
        for left, right, y in row['segments']:
            distance = max(left - x, x - right, 0.0)
            if distance < best_distance:
                best_distance = distance
                best = y
        return row['y'] if best is None else best

    def _geometry(self, objects):
        platforms = [o for o in objects if o['category'] == 'Platform' and o['width'] > 0 and o['height'] > 0]
        ladders = [o for o in objects if o['category'] == 'Ladder' and o['width'] > 0 and o['height'] > 0]
        signature = tuple(sorted((o['category'], o['x'], o['y'], o['width'], o['height']) for o in platforms + ladders))
        if signature == self.signature:
            return
        self.raw_ladders = [(o['x'] + o['width'] * 0.5, o['y'], o['y'] + o['height']) for o in ladders]
        if not platforms:
            return
        self.signature = signature
        self.active = None
        self.row_lock = None
        self.goal_wait = 0
        groups = []
        for p in sorted(platforms, key=lambda z: (z['y'], z['x'])):
            y = p['y']
            if groups and y - groups[-1]['maximum'] <= 5 and y - groups[-1]['minimum'] <= 14:
                g = groups[-1]
                g['objects'].append(p)
                g['maximum'] = y
            else:
                groups.append({'minimum': y, 'maximum': y, 'objects': [p]})
        rows = []
        for g in groups:
            ps = g['objects']
            ys = sorted(p['y'] for p in ps)
            spans = []
            segments = []
            for p in ps:
                segments.append((float(p['x']), float(p['x'] + p['width']), float(p['y'])))
            for left, right, y in sorted(segments):
                if spans and left <= spans[-1][1] + 2:
                    spans[-1][1] = max(spans[-1][1], right)
                else:
                    spans.append([left, right])
            rows.append({'y': float(ys[len(ys) // 2]), 'spans': spans, 'segments': segments})
        self.rows = rows
        columns = []
        for l in sorted(ladders, key=lambda z: (z['x'] + z['width'] * 0.5, z['y'])):
            cx = l['x'] + l['width'] * 0.5
            match = None
            for c in columns:
                if abs(c['x'] - cx) <= 2.5:
                    match = c
                    break
            if match is None:
                match = {'x': cx, 'intervals': []}
                columns.append(match)
            match['intervals'].append((float(l['y']), float(l['y'] + l['height'])))
        edges = {}
        for c in columns:
            merged = []
            for lo, hi in sorted(c['intervals']):
                if merged and lo <= merged[-1][1] + 8:
                    merged[-1][1] = max(merged[-1][1], hi)
                else:
                    merged.append([lo, hi])
            cx = c['x']
            for lo, hi in merged:
                for i in range(len(rows) - 1):
                    upper = self._surface(i, cx)
                    lower = self._surface(i + 1, cx)
                    gap = lower - upper
                    if gap < 8:
                        continue
                    coverage = max(0.0, min(hi, lower) - max(lo, upper))
                    tolerance = max(13.0, gap * 0.40)
                    if coverage >= min(12.0, gap * 0.35) and lo <= upper + tolerance and hi >= lower - tolerance:
                        key = (int(round(cx)), int(rows[i]['y']), int(rows[i + 1]['y']))
                        edges[key] = {'key': key, 'x': cx, 'top': i, 'bottom': i + 1}
        self.edges = list(edges.values())
        self.edge_map = edges

    def _observe_bombs(self, objects, dt):
        current = []
        for o in objects:
            if o['category'] in ('Bomb', 'MagicBomb') and o['width'] > 0 and o['height'] > 0:
                current.append({'category': o['category'], 'x': o['x'] + o['width'] * 0.5, 'y': float(o['y']), 'w': float(o['width']), 'h': float(o['height']), 'vx': 0.0, 'vy': 0.0})
        pairs = []
        for i, b in enumerate(current):
            for j, old in enumerate(self.tracks):
                if b['category'] != old['category']:
                    continue
                dx = b['x'] - old['x'] - old['vx'] * dt
                dy = b['y'] - old['y'] - old['vy'] * dt
                distance = dx * dx + dy * dy
                if distance < max(24.0, 12.0 * dt) ** 2:
                    pairs.append((distance, i, j))
        used_new = set()
        used_old = set()
        for distance, i, j in sorted(pairs):
            if i in used_new or j in used_old:
                continue
            used_new.add(i)
            used_old.add(j)
            b = current[i]
            old = self.tracks[j]
            for field, velocity in (('x', 'vx'), ('y', 'vy')):
                value = max(-14.0, min(14.0, (b[field] - old[field]) / dt))
                if value * old[velocity] > 0:
                    value = value * 0.85 + old[velocity] * 0.15
                b[velocity] = value
        self.tracks = current

    def _horizontal_cost(self, row_index, a, b):
        left, right = min(a, b), max(a, b)
        cost = (right - left) / max(1.0, self.speed)
        position = left
        for lo, hi in self.rows[row_index]['spans']:
            if hi < left:
                continue
            if lo > right:
                break
            gap = min(lo, right) - position
            if gap > 4:
                cost += 4.0 + gap * 0.35
                if gap > 34:
                    cost += 160.0 + gap * 2.0
            position = max(position, hi)
        if right > position + 4:
            cost += (right - position) * 0.4
        y = self.rows[row_index]['y'] + self.offset
        for bomb in self.tracks:
            if left - 8 <= bomb['x'] <= right + 8 and y - 19 <= bomb['y'] + bomb['h'] <= y + 10:
                cost += max(1.0, 5.0 - abs(bomb['x'] - a) / 25.0)
        if self.kong is not None:
            k = self.kong
            if abs(k['y'] + k['height'] - y) < 16 and right > k['x'] and left < k['x'] + k['width']:
                cost += 35.0
        for zx, zy, when in self.deathzones:
            if abs(zy - y) < 13 and left - 8 <= zx <= right + 8:
                cost += 18.0 * max(0.0, 1.0 - (self.time - when) / 900.0)
        return cost + 0.02

    def _plan(self, row, px):
        reachable = {row}
        changed = True
        while changed:
            changed = False
            for e in self.edges:
                if e['top'] in reachable or e['bottom'] in reachable:
                    old_size = len(reachable)
                    reachable.add(e['top'])
                    reachable.add(e['bottom'])
                    changed = changed or len(reachable) != old_size
        if self.princess is not None:
            p = self.princess
            gx = p['x'] + p['width'] * 0.5
            gf = p['y'] + p['height']
            goal_row = min(reachable, key=lambda i: abs(self._surface(i, gx) + self.offset - gf))
        else:
            goal_row = min(reachable)
            spans = self.rows[goal_row]['spans']
            gx = spans[-1][1] - 8 if spans else 145.0
            if self.kong is not None and self.kong['x'] > 80:
                gx = spans[0][0] + 8 if spans else 15.0
        gx = max(4.0, min(156.0, gx))
        nodes = [(row, px)]
        links = {}
        for e in self.edges:
            bottom = len(nodes)
            nodes.append((e['bottom'], e['x']))
            top = len(nodes)
            nodes.append((e['top'], e['x']))
            links[bottom] = (top, e, -1)
            links[top] = (bottom, e, 1)
        goal = len(nodes)
        nodes.append((goal_row, gx))
        by_row = {}
        for i, (r, x) in enumerate(nodes):
            by_row.setdefault(r, []).append(i)
        distances = [float('inf')] * len(nodes)
        distances[0] = 0.0
        parents = {}
        queue = [(0.0, 0)]
        while queue:
            distance, i = heapq.heappop(queue)
            if distance != distances[i]:
                continue
            if i == goal:
                break
            r, x = nodes[i]
            neighbors = []
            for j in by_row[r]:
                if i != j:
                    neighbors.append((j, self._horizontal_cost(r, x, nodes[j][1]), None))
            if i in links:
                j, e, direction = links[i]
                gap = abs(self._surface(e['bottom'], e['x']) - self._surface(e['top'], e['x']))
                cost = gap / max(1.0, self.climb_speed) + 1.5
                if direction > 0:
                    cost = cost * 1.35 + 7.0
                if self.blocked.get(e['key'], -1) > self.time:
                    cost += 220.0
                for bomb in self.tracks:
                    if abs(bomb['x'] - e['x']) < 11 and self.rows[e['top']]['y'] - 16 < bomb['y'] < self.rows[e['bottom']]['y'] + 5:
                        cost += 7.0
                neighbors.append((j, cost, (e['key'], direction)))
            for j, cost, kind in neighbors:
                candidate = distance + cost
                if candidate < distances[j]:
                    distances[j] = candidate
                    parents[j] = (i, kind)
                    heapq.heappush(queue, (candidate, j))
        if goal not in parents:
            return None, gx, row
        path = []
        cursor = goal
        while cursor != 0:
            previous, kind = parents[cursor]
            path.append(kind)
            cursor = previous
        for kind in reversed(path):
            if kind is not None:
                return kind, gx, goal_row
        return None, gx, goal_row

    def _new_active(self, edge, direction):
        self.goal_wait = 0
        return {'key': edge['key'], 'direction': direction, 'from': edge['bottom'] if direction < 0 else edge['top'], 'to': edge['top'] if direction < 0 else edge['bottom'], 'stage': 'approach', 'travel': 0.0, 'stall': 0, 'phase': 0, 'start': self.time, 'retreat': False}

    def _navigation(self, px, feet, dx, dy):
        tolerance = max(1.5, min(3.0, self.speed * 0.56))
        if not self.rows:
            candidates = [l for l in self.raw_ladders if l[1] < feet - 5 and l[2] >= feet - 14]
            if not candidates:
                candidates = [l for l in self.raw_ladders if l[1] < feet - 5]
            if candidates:
                l = min(candidates, key=lambda z: abs(z[2] - feet) * 2 + abs(z[0] - px))
                self.target_x = l[0]
            elif self.princess:
                self.target_x = self.princess['x'] + self.princess['width'] * 0.5
            else:
                self.target_x = 145.0 if (self.time // 100) % 2 == 0 else 15.0
            self.target_row = -1
            if abs(self.target_x - px) <= tolerance:
                return 2
            return 3 if self.target_x > px else 4
        for attempt in range(3):
            if self.active is not None:
                a = self.active
                e = self.edge_map.get(a['key'])
                if e is None:
                    self.active = None
                    continue
                source = self._surface(a['from'], e['x']) + self.offset
                destination = self._surface(a['to'], e['x']) + self.offset
                action = 2 if a['direction'] < 0 else 5
                if a['retreat']:
                    self.target_x = e['x']
                    self.target_row = a['from']
                    if abs(feet - source) < 7 or self.time - a['start'] > 240:
                        self.blocked[a['key']] = self.time + 350
                        self.currow = a['from']
                        self.row_lock = (self.currow, self.time + 3)
                        self.active = None
                        continue
                    return 5 if action == 2 else 2
                if self.prev is not None and self.last_active == a['key'] and self.last_action == action:
                    progress = dy * a['direction']
                    if progress > 0.25:
                        a['travel'] += progress
                        a['stall'] = 0
                        a['stage'] = 'climb'
                    else:
                        a['stall'] += 1
                reached = (feet <= destination + 1.5) if a['direction'] < 0 else (feet >= destination - 1.5)
                plateau = a['stall'] >= 3 and abs(feet - destination) < 10 and a['travel'] > abs(destination - source) * 0.35
                if a['travel'] > 1 and (reached or plateau):
                    offset = px - e['x']
                    if abs(offset) <= 12:
                        self.align[a['key']] = offset
                    raw_offset = feet - self._surface(a['to'], px)
                    if -8 <= raw_offset <= 12 and a['stall'] >= 2:
                        self.offset = self.offset * 0.7 + raw_offset * 0.3
                    self.currow = a['to']
                    self.row_lock = (self.currow, self.time + 3)
                    self.active = None
                    continue
                if self.time - a['start'] > 180:
                    if a['travel'] > 6 and abs(feet - source) > 9:
                        a['retreat'] = True
                        return 5 if action == 2 else 2
                    self.blocked[a['key']] = self.time + 300
                    self.active = None
                    continue
                if a['stall'] >= 5 and a['stage'] == 'climb' and a['travel'] > 6 and abs(feet - destination) >= 10:
                    a['retreat'] = True
                    return 5 if action == 2 else 2
                offsets = (0, -2, 2, -4, 4, -6, 6, -9, 9, -12, 12)
                if a['stall'] >= 4:
                    a['phase'] += 1
                    a['stall'] = 0
                    a['stage'] = 'approach'
                    if a['phase'] >= len(offsets):
                        self.blocked[a['key']] = self.time + 400
                        self.active = None
                        continue
                aim = e['x'] + self.align.get(a['key'], 0.0) + offsets[a['phase']]
                aim = max(3.0, min(157.0, aim))
                self.target_x = aim
                self.target_row = a['to']
                if a['stage'] == 'climb' and abs(px - aim) < 9:
                    return action
                if abs(aim - px) > tolerance:
                    return 3 if aim > px else 4
                return action
            row = max(0, min(len(self.rows) - 1, self.currow))
            plan, gx, goal_row = self._plan(row, px)
            if plan is not None:
                key, direction = plan
                self.active = self._new_active(self.edge_map[key], direction)
                continue
            if self.goal_wait >= 16:
                gx += (0, -6, 6, -12, 12)[((self.goal_wait - 16) // 8) % 5]
            gx = max(4.0, min(156.0, gx))
            self.target_x = gx
            self.target_row = goal_row
            if abs(gx - px) > tolerance:
                return 3 if gx > px else 4
            self.goal_wait += 1
            return 1 if self.goal_wait % 12 == 0 else 2
        return 2

    def _curve(self, phase):
        if phase <= 0 or phase >= self.jump_duration:
            return 0.0
        fraction = phase / self.jump_duration
        return -4.0 * self.jump_height * fraction * (1.0 - fraction)

    def _risk(self, action, px, feet, width, height):
        vx = self.speed if action == 3 else -self.speed if action == 4 else 0.0
        vy = 0.0
        climbing = self.active is not None and abs(px - self.target_x) < max(6.0, self.speed)
        if climbing and action in (2, 5):
            vy = -self.climb_speed if action == 2 else self.climb_speed
            if self.active['stage'] != 'climb':
                vy *= 0.8
        airborne = self.jump is not None and self.jump['took']
        phase = self.time - self.jump['start'] if airborne else 0
        worst = 0.0
        total = 0.0
        for future in (0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0):
            if action == 1 and not airborne:
                shift = self._curve(future)
                travel = self.face * self.speed * (self.jump_auto * min(future, 1.0) + max(0.0, future - 1.0))
            else:
                shift = self._curve(phase + future) - self._curve(phase) if airborne else vy * future
                travel = vx * future
            player_x = px + travel
            player_top = feet + shift - height + 2.0
            player_bottom = feet + shift - 1.0
            for b in self.tracks:
                bx = b['x'] + b['vx'] * future
                by = b['y'] + b['vy'] * future
                half = (width + b['w']) * 0.5 + (2.0 if b['category'] == 'MagicBomb' else 1.0)
                horizontal = half - abs(bx - player_x)
                vertical = min(player_bottom, by + b['h']) - max(player_top, by)
                if horizontal > 0 and vertical > 0:
                    risk = min(1.0, horizontal / max(2.0, half * 0.7)) * min(1.0, vertical / 3.0) / (future + 0.4)
                    worst = max(worst, risk)
                    total += risk
        return worst + total * 0.035

    def _avoid(self, normal, px, feet, width, height):
        if not self.tracks:
            return normal
        risk = self._risk(normal, px, feet, width, height)
        if risk < 0.035:
            return normal
        climbing = self.active is not None and self.active['stage'] == 'climb' and not self.on_floor
        airborne = self.jump is not None and self.jump['took']
        candidates = [normal]
        if climbing:
            candidates.extend((2, 5, 0))
        else:
            candidates.extend((3, 4, 0))
            if self.jump is None and self.time - self.last_fire >= 3 and self.on_floor:
                candidates.append(1)
        best = normal
        best_cost = risk * 50.0
        for action in candidates:
            if action == normal:
                continue
            deviation = 0.7 if action == 1 else 1.25 if action == 0 else 2.0
            if action in (3, 4):
                direction = 1 if action == 3 else -1
                if (self.target_x - px) * direction > 0:
                    deviation = 1.0
                endpoint = px + direction * self.speed * 2
                if endpoint < width * 0.5 + 1 or endpoint > 159 - width * 0.5:
                    deviation += 25.0
                if self.on_floor and 0 <= self.currow < len(self.rows):
                    spans = self.rows[self.currow]['spans']
                    support_distance = min(max(lo - endpoint, endpoint - hi, 0.0) for lo, hi in spans)
                    if support_distance > 5 and not airborne:
                        deviation += 15.0
            if climbing and action in (2, 5) and action != normal:
                deviation = 2.5
            cost = self._risk(action, px, feet, width, height) * 50.0 + deviation
            if cost < best_cost:
                best_cost = cost
                best = action
        return best

    def _gap_ahead(self, action, px):
        if not (0 <= self.currow < len(self.rows)):
            return False
        spans = self.rows[self.currow]['spans']
        direction = 1 if action == 3 else -1
        for i, (left, right) in enumerate(spans):
            if left - 3 <= px <= right + 3:
                edge = right if direction > 0 else left
                distance = (edge - px) * direction
                next_index = i + direction
                if -2 <= distance <= max(9.0, self.speed * 2.5) and 0 <= next_index < len(spans):
                    next_edge = spans[next_index][0] if direction > 0 else spans[next_index][1]
                    gap = abs(next_edge - edge)
                    if 4 < gap <= 36 and (self.target_x - edge) * direction > 3:
                        return True
        return False

    def _finish(self, action, state):
        action = int(action)
        if action == 3:
            self.face = 1
        elif action == 4:
            self.face = -1
        if action == 1:
            self.last_fire = self.time
            if state is not None and self.jump is None and self.on_floor:
                self.jump = {'base': state['feet'], 'minimum': state['feet'], 'start': self.time, 'row': self.currow, 'took': False}
        self.last_active = self.active['key'] if self.active is not None else None
        self.last_action = action
        if state is not None:
            state['row'] = self.currow
        self.prev = state
        return action

    def _act(self, observation):
        t = observation['episode_step']
        if t < self.time or (t == 0 and self.time >= 0):
            self.reset()
        dt = max(1, t - self.time) if self.time >= 0 else 1
        self.time = t
        objects = observation['objects']
        self.princess = next((o for o in objects if o['category'] == 'Princess'), None)
        self.kong = next((o for o in objects if o['category'] == 'Kong'), None)
        self._geometry(objects)
        self._observe_bombs(objects, dt)
        life_object = next((o for o in objects if o['category'] == 'Lives'), None)
        life = life_object['value'] if life_object is not None else None
        lost_life = life is not None and self.lives is not None and life < self.lives
        if life is not None:
            self.lives = life
        players = [o for o in objects if o['category'] == 'Player' and o['width'] > 0 and o['height'] > 0]
        if not players:
            self.active = None
            self.jump = None
            self.row_lock = None
            self.goal_wait = 0
            self.still = 0
            self.on_floor = False
            self.face = 1
            return self._finish(1, None)
        p = max(players, key=lambda o: o['width'] * o['height'])
        width = float(p['width'])
        height = float(p['height'])
        px = p['x'] + width * 0.5
        feet = p['y'] + height
        old = self.prev
        dx = (px - old['px']) / dt if old is not None else 0.0
        dy = (feet - old['feet']) / dt if old is not None else 0.0
        teleport = old is not None and (abs(px - old['px']) > 26 or abs(feet - old['feet']) > 27)
        if lost_life or teleport:
            if lost_life and old is not None:
                self.deathzones.append((old['px'], old['feet'] - self.offset, self.time))
                self.deathzones = self.deathzones[-12:]
            self.active = None
            self.jump = None
            self.row_lock = None
            self.goal_wait = 0
            self.prev = None
            old = None
            dx = dy = 0.0
        if old is not None and abs(dx) < 0.2 and abs(dy) < 0.2:
            self.still += 1
        else:
            self.still = 0
        if old is not None and self.last_action in (3, 4) and abs(dy) < 0.8 and self.jump is None:
            measured = abs(dx)
            if 0.6 <= measured <= 10 and dx * (1 if self.last_action == 3 else -1) > 0:
                self.speed = self.speed * 0.8 + measured * 0.2
        if old is not None and self.active is not None and self.last_action in (2, 5):
            measured = abs(dy)
            if 0.4 < measured < 10:
                self.climb_speed = self.climb_speed * 0.85 + measured * 0.15
        if self.jump is not None:
            j = self.jump
            age = self.time - j['start']
            j['minimum'] = min(j['minimum'], feet)
            if feet < j['base'] - 2:
                j['took'] = True
            if old is not None and self.last_action == 1 and age <= 2 and dy < -0.3:
                ratio = max(0.0, min(1.5, abs(dx) / max(0.8, self.speed)))
                self.jump_auto = self.jump_auto * 0.45 + ratio * 0.55
            landed = j['took'] and age >= 3 and feet >= j['base'] - 2 and dy >= -0.3
            if landed:
                actual_height = j['base'] - j['minimum']
                if 4 <= age <= 26 and 5 <= actual_height <= 45:
                    self.jump_duration = self.jump_duration * 0.7 + age * 0.3
                    self.jump_height = self.jump_height * 0.7 + actual_height * 0.3
                if 0 <= j['row'] < len(self.rows):
                    self.row_lock = (j['row'], self.time + 2)
                self.jump = None
            elif age > max(26, self.jump_duration * 2.0) or (not j['took'] and age > 3):
                self.jump = None
        if self.rows:
            distances = [abs(feet - self.offset - self._surface(i, px)) for i in range(len(self.rows))]
            nearest = min(range(len(self.rows)), key=lambda i: distances[i])
            if old is not None and self.jump is None and self.last_action in (3, 4) and abs(dy) < 0.35:
                raw = feet - self._surface(nearest, px)
                if -8 <= raw <= 12:
                    self.offset = self.offset * 0.85 + raw * 0.15
                    distances = [abs(feet - self.offset - self._surface(i, px)) for i in range(len(self.rows))]
                    nearest = min(range(len(self.rows)), key=lambda i: distances[i])
            self.currow = nearest
            if self.row_lock is not None:
                r, until = self.row_lock
                if self.time <= until and 0 <= r < len(self.rows) and distances[r] < 14:
                    self.currow = r
                elif self.time > until:
                    self.row_lock = None
            if self.jump is not None and self.jump['took'] and 0 <= self.jump['row'] < len(self.rows):
                self.currow = self.jump['row']
            if self.active is not None and self.active['key'] in self.edge_map and self.active['stage'] == 'climb':
                self.currow = self.active['from']
            airborne = self.jump is not None and self.jump['took']
            self.on_floor = distances[nearest] < 4.5 and not airborne
            if not airborne and abs(dy) < 0.5 and distances[nearest] < 9:
                self.on_floor = True
            if self.active is None and not airborne and distances[nearest] > 6:
                candidates = []
                for e in self.edges:
                    upper = self._surface(e['top'], e['x']) + self.offset
                    lower = self._surface(e['bottom'], e['x']) + self.offset
                    if upper + 4 < feet < lower - 4 and abs(px - e['x']) < 7:
                        candidates.append(e)
                if candidates:
                    e = min(candidates, key=lambda z: abs(z['x'] - px))
                    self.active = self._new_active(e, -1)
                    self.active['stage'] = 'climb'
                    self.active['travel'] = max(2.0, self._surface(e['bottom'], px) + self.offset - feet)
                    self.currow = e['bottom']
        else:
            self.currow = -1
            self.on_floor = abs(dy) < 0.5 and self.jump is None
        normal = self._navigation(px, feet, dx, dy)
        if normal in (3, 4) and self.on_floor and self.jump is None and self.time - self.last_fire >= 4:
            correct_face = self.face == (1 if normal == 3 else -1)
            if correct_face and self._gap_ahead(normal, px):
                normal = 1
            elif self.still >= 3 and self.last_action == normal and 7 < px < 153:
                normal = 1
        action = self._avoid(normal, px, feet, width, height)
        if action == 3 and px > 157:
            action = 2 if self.active is not None else 4
        elif action == 4 and px < 3:
            action = 2 if self.active is not None else 3
        if self.time % 128 == 0:
            self.blocked = {key: until for key, until in self.blocked.items() if until > self.time}
            self.deathzones = [z for z in self.deathzones if self.time - z[2] < 1000]
        state = {'px': px, 'feet': feet, 'row': self.currow, 'step': self.time}
        return self._finish(action, state)
