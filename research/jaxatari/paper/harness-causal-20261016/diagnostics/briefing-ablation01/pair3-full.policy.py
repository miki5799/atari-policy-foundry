import heapq


def sign(x):
    return (x > 0) - (x < 0)


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.prev = None
        self.last_action = 0
        self.now = 0
        self.layout_signature = None
        self.floors = []
        self.edges = []
        self.ladders = []
        self.offset = None
        self.speed = 4.0
        self.climb_speed = 3.0
        self.jump_duration = 6.0
        self.jump_span = 28.0
        self.tracks = []
        self.next_track = 0
        self.jump = None
        self.climb = None
        self.attempt = None
        self.pending = None
        self.align_offsets = {}
        self.ladder_bad = {}
        self.gap_bad = {}
        self.stable = 0
        self.unchanged = 0
        self.absent = 0
        self.dx = 0.0
        self.dy = 0.0
        self.jump_retry = -1
        self.roof_floor = None
        self.roof_ticks = 0

    def act(self, observation):
        try:
            action = self._act(observation)
        except Exception:
            action = 2
        if type(action) is not int or not 0 <= action <= 17:
            action = 0
        self.last_action = action
        return action

    def _act(self, observation):
        self.now = observation['episode_step']
        objects = observation['objects']
        platforms = []
        ladders = []
        bombs = []
        player = None
        princess = None
        self.bonus = 990
        for o in objects:
            category = o['category']
            if category == 'Player':
                player = o
            elif category == 'Platform':
                platforms.append((o['x'], o['y'], o['width'], o['height']))
            elif category == 'Ladder':
                ladders.append((o['x'], o['y'], o['width'], o['height']))
            elif category in ('Bomb', 'MagicBomb'):
                bombs.append(o)
            elif category == 'Princess':
                princess = o
            elif category == 'BonusPoints' and o['value'] is not None:
                self.bonus = o['value']
        self._layout(platforms, ladders)
        self._track_bombs(bombs)
        if player is None:
            self.prev = None
            self.jump = None
            self.climb = None
            self.attempt = None
            self.pending = None
            self.stable = 0
            self.unchanged = 0
            self.absent += 1
            return 1 if self.absent % 12 == 1 else 0
        self.absent = 0
        p = {'x': float(player['x']), 'y': float(player['y']),
             'w': float(player['width']), 'h': float(player['height'])}
        p['cx'] = p['x'] + p['w'] * 0.5
        p['foot'] = p['y'] + p['h']
        old = self.prev
        self.prev = (p['cx'], p['y'], p['foot'], self.now)
        dt = max(1, self.now - old[3]) if old is not None else 1
        self.dx = (p['cx'] - old[0]) / dt if old is not None else 0.0
        self.dy = (p['foot'] - old[2]) / dt if old is not None else 0.0
        if old is not None and (abs(p['cx'] - old[0]) > 48 or abs(p['foot'] - old[2]) > 48):
            self.jump = None
            self.climb = None
            self.attempt = None
            self.pending = None
            self.stable = 0
            self.unchanged = 0
        self.stable = self.stable + 1 if abs(self.dy) < 0.6 else 0
        self.unchanged = self.unchanged + 1 if abs(self.dx) < 0.3 and abs(self.dy) < 0.3 else 0
        if self.jump is None and self.last_action in (3, 4) and abs(self.dy) < 0.6:
            if 0.6 < abs(self.dx) < 13:
                self.speed = 0.72 * self.speed + 0.28 * abs(self.dx)
        if self.jump is None and self.last_action in (2, 5) and abs(self.dx) < 1.0:
            if 0.5 < abs(self.dy) < 12:
                self.climb_speed = 0.75 * self.climb_speed + 0.25 * abs(self.dy)
        if not self.floors:
            if ladders:
                target = min(ladders, key=lambda z: abs(z[0] + z[2] * 0.5 - p['cx']))
                delta = target[0] + target[2] * 0.5 - p['cx']
                return 2 if abs(delta) <= max(3, self.speed * 0.6) else (3 if delta > 0 else 4)
            return 2
        if self.offset is None:
            nearest = min(self.floors, key=lambda r: abs(p['foot'] - r['y']))
            difference = p['foot'] - nearest['y']
            self.offset = difference if abs(difference) <= 12 else 0.0
        f, distance = self._nearest_floor(p['foot'])
        if self.stable >= 3 and self.jump is None and self.climb is None and self.last_action in (0, 3, 4):
            candidate = p['foot'] - self.floors[f]['y']
            if abs(candidate - self.offset) <= 3 and self._solid(f, p['cx']):
                self.offset = 0.85 * self.offset + 0.15 * candidate
                f, distance = self._nearest_floor(p['foot'])
        if self.jump is not None:
            action = self._in_jump(p, f, distance)
            if action is not None:
                return action
        if self.attempt is not None and self.last_action == self.attempt['direction']:
            a = self.attempt
            vertical_sign = -1 if a['direction'] == 2 else 1
            if self.dy * vertical_sign > 0.4 and abs(p['cx'] - a['edge']['x']) < 18:
                e = a['edge']
                self.align_offsets[e['key']] = max(-8.0, min(8.0, p['cx'] - e['x']))
                self.climb = {'edge': e, 'direction': a['direction'], 'stuck': 0, 'age': 0}
                self.attempt = None
            elif abs(self.dy) < 0.5:
                a['failed'] += 1
                if a['failed'] % 12 == 0:
                    key = a['edge']['key']
                    self.ladder_bad[key] = min(5, self.ladder_bad.get(key, 0) + 1)
        if self.climb is not None:
            action = self._on_ladder(p)
            if action is not None:
                return action
        if self.pending is not None:
            action = self._pending_action(p, f, distance)
            if action is not None:
                return action
        if distance > 4.5:
            for e in self.edges:
                top = self.floors[e['u']]['y'] + self.offset
                bottom = self.floors[e['l']]['y'] + self.offset
                if top - 2 <= p['foot'] <= bottom + 3 and abs(p['cx'] - self._ladder_x(e)) <= max(3, e['w'] * 0.5, self.speed * 0.6):
                    if self.last_action in (2, 5) or self.stable >= 2:
                        self.climb = {'edge': e, 'direction': 2, 'stuck': 0, 'age': 0}
                        return 2
            below = [i for i, r in enumerate(self.floors) if r['y'] + self.offset >= p['foot'] - 2]
            landing_floor = below[0] if below else len(self.floors) - 1
            if not self._solid(landing_floor, p['cx'], 0):
                target = self._safe_x(landing_floor, p['cx'])
                return 3 if target > p['cx'] else 4
            return 0
        goal_x = princess['x'] + princess['width'] * 0.5 if princess is not None else 80.0
        plan = self._route(f, p['cx'], goal_x)
        target = plan['x']
        tolerance = max(2.0, self.speed * 0.55 + 0.25)
        if plan['kind'] == 'ladder':
            e = plan['edge']
            if self.attempt is None or self.attempt['edge']['key'] != e['key'] or self.attempt['direction'] != plan['direction']:
                self.attempt = {'edge': e, 'direction': plan['direction'], 'failed': 0}
            scan = (0, -1, 1, -2, 2, 0)[(self.attempt['failed'] // 2) % 6]
            target += scan * min(5.0, self.speed)
        else:
            self.attempt = None
        if plan['kind'] == 'goal':
            if self.roof_floor != f:
                self.roof_floor = f
                self.roof_ticks = 0
            if abs(p['cx'] - target) <= tolerance or self.roof_ticks:
                self.roof_ticks += 1
            if self.roof_ticks > 12:
                phase = ((self.roof_ticks - 13) // 16) % 4
                target = self._safe_x(f, target + (-10, 0, 10, 0)[phase])
        delta = target - p['cx']
        direction = sign(delta) if abs(delta) > tolerance else 0
        if direction:
            wanted = 3 if direction > 0 else 4
        elif plan['kind'] == 'ladder':
            wanted = plan['direction']
        else:
            wanted = 2
        gap = self._next_gap(f, p['cx'], target, direction)
        if gap is not None and plan['kind'] == 'ladder' and gap[0] - 2 <= target <= gap[1] + 2:
            gap = None
        can_jump = f > 0 and self.now >= self.jump_retry
        if gap is not None and can_jump:
            width = gap[1] - gap[0]
            margin = max(3.0, min(8.0, (self.jump_span - width - 4.0) * 0.5))
            trigger = max(margin, self.speed * 0.85 + 1.0)
            edge_distance = gap[0] - p['cx'] if direction > 0 else p['cx'] - gap[1]
            if edge_distance <= trigger + 0.5:
                move = 3 if direction > 0 else 4
                if self.last_action == move and self.dx * direction > 0.3:
                    return self._start_jump(p, f, direction, 'gap', gap)
                stage = 'prime' if edge_distance <= self.speed + 1.0 else 'fire'
                self.pending = {'kind': 'gap', 'stage': stage, 'direction': direction,
                                'gap': gap, 'floor': f, 'base': p['foot'], 'start': self.now}
                if stage == 'prime':
                    return 4 if direction > 0 else 3
                return move
        moving_x = direction * self.speed if wanted in (3, 4) else 0.0
        danger, threat = self._threat(p, moving_x, 0.0)
        lead = self._jump_lead()
        if plan['kind'] == 'ladder' and direction == 0 and danger > 0.9:
            return wanted
        if direction and can_jump:
            for b in self.tracks:
                if b['age'] < 2 or abs(b['vy']) > 2.5 or abs(b['y'] + b['h'] - p['foot']) > 10:
                    continue
                separation = (b['cx'] - p['cx']) * direction
                forward_speed = b['vx'] * direction
                if 0 < separation < max(16, self.speed * 3) and 0.3 < forward_speed < self.speed + 0.6:
                    return 0
                radius = (p['w'] + b['w']) * 0.5
                if -max(28, abs(b['vx']) * 5) < separation < -radius - 5 and forward_speed > self.speed + 0.25:
                    self.pending = {'kind': 'still', 'start': self.now, 'base': p['foot'], 'floor': f}
                    return 0
        if danger <= lead and can_jump:
            current_direction = 1 if self.last_action == 3 else (-1 if self.last_action == 4 else 0)
            if current_direction and threat is not None and (threat['cx'] - p['cx']) * current_direction < 0:
                stopped_danger, unused = self._threat(p, 0.0, 0.0)
                if stopped_danger > 1.2:
                    self.pending = {'kind': 'still', 'start': self.now, 'base': p['foot'], 'floor': f}
                    return 0
            return self._start_jump(p, f, current_direction, 'bomb', None)
        if danger <= 1.0 and not can_jump and threat is not None and f == 0:
            escape = -sign(threat['cx'] - p['cx'])
            row = self.floors[f]
            if row['left'] + 4 < p['cx'] + escape * self.speed < row['right'] - 4:
                return 3 if escape > 0 else 4
        if self.unchanged > 10 and wanted in (3, 4) and self.last_action == wanted and can_jump:
            return self._start_jump(p, f, direction, 'stuck', None)
        return wanted

    def _layout(self, platforms, ladders):
        if not platforms:
            return
        signature = (tuple(sorted(platforms)), tuple(sorted(ladders)))
        if signature == self.layout_signature:
            return
        self.layout_signature = signature
        rows = []
        for x, y, w, h in sorted(platforms, key=lambda z: (z[1], z[0])):
            if w <= 0 or h <= 0:
                continue
            if not rows or y - rows[-1]['y'] > 3:
                rows.append({'y': float(y), 'parts': []})
            rows[-1]['parts'].append((max(0.0, float(x)), min(160.0, float(x + w))))
        self.floors = []
        for row in rows:
            intervals = []
            for a, b in sorted(row['parts']):
                if b <= a:
                    continue
                if intervals and a <= intervals[-1][1] + 2:
                    intervals[-1] = (intervals[-1][0], max(b, intervals[-1][1]))
                else:
                    intervals.append((a, b))
            if intervals:
                self.floors.append({'y': row['y'], 'intervals': intervals,
                                    'left': intervals[0][0], 'right': intervals[-1][1]})
        merged = []
        for x, y, w, h in sorted(ladders, key=lambda z: (z[0] + z[2] * 0.5, z[1])):
            if w <= 0 or h <= 0:
                continue
            box = [float(x), float(y), float(x + w), float(y + h)]
            found = False
            for old in merged:
                if abs((old[0] + old[2] - box[0] - box[2]) * 0.5) <= 3 and box[1] <= old[3] + 6 and box[3] >= old[1] - 6:
                    old[0] = min(old[0], box[0])
                    old[1] = min(old[1], box[1])
                    old[2] = max(old[2], box[2])
                    old[3] = max(old[3], box[3])
                    found = True
                    break
            if not found:
                merged.append(box)
        self.ladders = merged
        self.edges = []
        seen = set()
        n = len(self.floors)
        for x0, y0, x1, y1 in merged:
            pairs = []
            for i in range(n - 1):
                upper = self.floors[i]['y']
                lower = self.floors[i + 1]['y']
                height = lower - upper
                coverage = min(y1, lower) - max(y0, upper)
                slack = min(10.0, height * 0.43)
                if height > 5 and coverage >= height * 0.42 and y0 <= upper + slack and y1 >= lower - slack:
                    pairs.append((i, i + 1))
            if not pairs and n > 1:
                u = min(range(n), key=lambda i: abs(self.floors[i]['y'] - y0))
                l = min(range(n), key=lambda i: abs(self.floors[i]['y'] - y1))
                if u < l:
                    pairs = [(i, i + 1) for i in range(u, l)]
                elif y1 - y0 > 4:
                    i = min(range(n - 1), key=lambda j: abs(self.floors[j]['y'] - y0) + abs(self.floors[j + 1]['y'] - y1))
                    error = abs(self.floors[i]['y'] - y0) + abs(self.floors[i + 1]['y'] - y1)
                    if error < 24:
                        pairs = [(i, i + 1)]
            for u, l in pairs:
                cx = (x0 + x1) * 0.5
                key = (round(cx, 1), self.floors[u]['y'], self.floors[l]['y'])
                if key not in seen:
                    seen.add(key)
                    self.edges.append({'u': u, 'l': l, 'x': cx, 'w': x1 - x0, 'key': key})
        self.jump = None
        self.climb = None
        self.attempt = None
        self.pending = None
        self.align_offsets = {}
        self.ladder_bad = {}
        self.roof_floor = None
        self.roof_ticks = 0

    def _nearest_floor(self, foot):
        index = min(range(len(self.floors)), key=lambda i: abs(foot - self.offset - self.floors[i]['y']))
        return index, abs(foot - self.offset - self.floors[index]['y'])

    def _solid(self, f, x, margin=1.5):
        return any(a - margin <= x <= b + margin for a, b in self.floors[f]['intervals'])

    def _safe_x(self, f, x):
        candidates = []
        for a, b in self.floors[f]['intervals']:
            margin = min(3.0, (b - a) * 0.25)
            candidates.append(max(a + margin, min(b - margin, x)))
        return min(candidates, key=lambda q: abs(q - x))

    def _gaps(self, f):
        intervals = self.floors[f]['intervals']
        return [(intervals[i][1], intervals[i + 1][0]) for i in range(len(intervals) - 1)
                if intervals[i + 1][0] - intervals[i][1] > 3]

    def _next_gap(self, f, x, target, direction):
        if not direction:
            return None
        candidates = []
        for a, b in self._gaps(f):
            if direction > 0 and b > x and a < target:
                candidates.append((a, b))
            elif direction < 0 and a < x and b > target:
                candidates.append((a, b))
        if not candidates:
            return None
        return min(candidates, key=lambda g: abs((g[0] if direction > 0 else g[1]) - x))

    def _ladder_x(self, e):
        return e['x'] + self.align_offsets.get(e['key'], 0.0)

    def _walk_cost(self, f, a, b):
        lo, hi = sorted((a, b))
        cost = (hi - lo) / max(1.0, self.speed) + 0.015
        for left, right in self._gaps(f):
            overlap = max(0.0, min(hi, right) - max(lo, left))
            if overlap:
                width = right - left
                key = (self.floors[f]['y'], left, right)
                penalty = 4.0 + width / 8.0 + max(0.0, width - self.jump_span + 4.0) * 0.8
                penalty += self.gap_bad.get(key, 0.0)
                cost += penalty * overlap / width
        return cost

    def _route(self, f, cx, goal_x):
        reachable = {f}
        changed = True
        while changed:
            changed = False
            for e in self.edges:
                if e['u'] in reachable or e['l'] in reachable:
                    before = len(reachable)
                    reachable.add(e['u'])
                    reachable.add(e['l'])
                    changed = changed or len(reachable) != before
        top = min(reachable)
        goal_x = self._safe_x(top, goal_x)
        vertices = []
        vertical = {}
        for k, e in enumerate(self.edges):
            a = len(vertices)
            x = self._ladder_x(e)
            vertices.append((e['u'], x, k))
            b = len(vertices)
            vertices.append((e['l'], x, k))
            vertical[a] = (b, k, 5)
            vertical[b] = (a, k, 2)
        start = len(vertices)
        vertices.append((f, cx, -1))
        goal = len(vertices)
        vertices.append((top, goal_x, -1))
        groups = [[] for unused in self.floors]
        for i, vertex in enumerate(vertices):
            groups[vertex[0]].append(i)
        distances = [float('inf')] * len(vertices)
        parents = [-1] * len(vertices)
        distances[start] = 0.0
        queue = [(0.0, start)]
        while queue:
            distance, v = heapq.heappop(queue)
            if distance > distances[v] + 1e-8:
                continue
            if v == goal:
                break
            floor, x, unused = vertices[v]
            for w in groups[floor]:
                if w == v:
                    continue
                value = distance + self._walk_cost(floor, x, vertices[w][1])
                if value + 1e-8 < distances[w]:
                    distances[w] = value
                    parents[w] = v
                    heapq.heappush(queue, (value, w))
            if v in vertical:
                w, k, direction = vertical[v]
                e = self.edges[k]
                height = self.floors[e['l']]['y'] - self.floors[e['u']]['y']
                value = distance + height / max(1.0, self.climb_speed) + 1.0
                value += self.ladder_bad.get(e['key'], 0) * 8
                if direction == 5:
                    value += 10
                if value + 1e-8 < distances[w]:
                    distances[w] = value
                    parents[w] = v
                    heapq.heappush(queue, (value, w))
        if parents[goal] == -1:
            return {'kind': 'goal', 'x': self._safe_x(f, goal_x), 'top': f}
        path = [goal]
        while path[-1] != start:
            path.append(parents[path[-1]])
        path.reverse()
        first = path[1]
        if first == goal:
            return {'kind': 'goal', 'x': goal_x, 'top': top}
        if len(path) > 2 and vertices[path[2]][0] != vertices[first][0]:
            e = self.edges[vertices[first][2]]
            direction = 2 if vertices[path[2]][0] < vertices[first][0] else 5
            return {'kind': 'ladder', 'x': vertices[first][1], 'edge': e, 'direction': direction, 'top': top}
        return {'kind': 'walk', 'x': vertices[first][1], 'top': top}

    def _track_bombs(self, objects):
        fresh = []
        for o in objects:
            fresh.append({'cx': o['x'] + o['width'] * 0.5, 'y': float(o['y']),
                          'w': float(o['width']), 'h': float(o['height']),
                          'category': o['category'], 'step': self.now})
        pairs = []
        for i, b in enumerate(fresh):
            for j, old in enumerate(self.tracks):
                dt = max(1, self.now - old['step'])
                dx = b['cx'] - old['cx'] - old['vx'] * dt
                dy = b['y'] - old['y'] - old['vy'] * dt
                score = dx * dx + dy * dy
                if b['category'] != old['category']:
                    score += 25
                if score < (20 * dt + 6) ** 2:
                    pairs.append((score, i, j))
        used_new = set()
        used_old = set()
        for unused, i, j in sorted(pairs):
            if i in used_new or j in used_old:
                continue
            b, old = fresh[i], self.tracks[j]
            dt = max(1, self.now - old['step'])
            vx = (b['cx'] - old['cx']) / dt
            vy = (b['y'] - old['y']) / dt
            if old['age'] > 1 and vx * old['vx'] >= 0:
                vx = vx * 0.75 + old['vx'] * 0.25
            if old['age'] > 1 and vy * old['vy'] > 0:
                vy = vy * 0.8 + old['vy'] * 0.2
            b.update(vx=vx, vy=vy, age=old['age'] + 1, id=old['id'])
            used_new.add(i)
            used_old.add(j)
        for i, b in enumerate(fresh):
            if i not in used_new:
                b.update(vx=0.0, vy=0.0, age=1, id=self.next_track)
                self.next_track += 1
        self.tracks = fresh

    def _threat(self, p, mx, my):
        earliest = 99.0
        threat = None
        for b in self.tracks:
            radius = max(3.0, (p['w'] + b['w']) * 0.5 - 0.5)
            for i in range(9):
                t = i * 0.5
                if t >= earliest:
                    break
                bx = b['cx'] + b['vx'] * t
                px = p['cx'] + mx * t
                if abs(bx - px) > radius:
                    continue
                py = p['y'] + my * t + 1.0
                bottom = p['foot'] + my * t - 0.5
                by = b['y'] + b['vy'] * t + 0.5
                bb = by + b['h'] - 1.0
                if bb >= py and by <= bottom:
                    earliest = t
                    threat = b
                    break
        return earliest, threat

    def _jump_lead(self):
        return max(1.1, min(2.5, self.jump_duration * 0.5 - 0.8))

    def _start_jump(self, p, f, direction, reason, gap):
        target = p['cx'] + direction * self.jump_span
        if gap is not None:
            target = gap[1] + max(4, p['w'] * 0.35) if direction > 0 else gap[0] - max(4, p['w'] * 0.35)
        elif direction:
            upcoming = self._next_gap(f, p['cx'], target, direction)
            if upcoming is not None:
                a, b = upcoming
                if a - 2 < target < b + 3:
                    far = b + 4 if direction > 0 else a - 4
                    near = a - 5 if direction > 0 else b + 5
                    target = far if abs(far - p['cx']) <= self.jump_span * 1.05 else near
        self.jump = {'start': self.now, 'base': p['foot'], 'x': p['cx'], 'floor': f,
                     'direction': direction, 'reason': reason, 'gap': gap, 'peak': p['foot'],
                     'lifted': False, 'target': target, 'boost': False, 'marked': False}
        self.pending = None
        self.attempt = None
        return 1

    def _in_jump(self, p, f, distance):
        j = self.jump
        age = self.now - j['start']
        j['peak'] = min(j['peak'], p['foot'])
        if p['foot'] < j['base'] - 2:
            j['lifted'] = True
        on_floor = distance <= 2.8 and self._solid(f, p['cx'])
        same_landing = on_floor and f == j['floor'] and p['foot'] >= j['base'] - 2.5 and self.dy >= -0.5
        higher_landing = on_floor and p['foot'] < j['base'] - 8 and self.stable >= 2
        if j['lifted'] and age >= 2 and (same_landing or higher_landing):
            if same_landing and 2 <= age <= 18:
                self.jump_duration = self.jump_duration * 0.55 + age * 0.45
                span = abs(p['cx'] - j['x'])
                if j['direction'] and span >= 8:
                    self.jump_span = self.jump_span * 0.5 + span * 0.5
            self.jump = None
            self.jump_retry = self.now + 1
            return None
        if age >= 3 and not j['lifted'] and self.stable >= 2:
            self.jump = None
            self.jump_retry = self.now + 2
            return None
        if age > 25:
            self.jump = None
            return None
        if p['foot'] > j['base'] + 8 and j['gap'] is not None and not j['marked']:
            a, b = j['gap']
            key = (self.floors[j['floor']]['y'], a, b)
            self.gap_bad[key] = min(40.0, self.gap_bad.get(key, 0.0) + 12.0)
            if len(self.gap_bad) > 256:
                self.gap_bad.pop(next(iter(self.gap_bad)))
            j['marked'] = True
        spacing = 22.0
        if len(self.floors) > 1:
            spacing = min(self.floors[i + 1]['y'] - self.floors[i]['y'] for i in range(len(self.floors) - 1))
        if j['base'] - p['foot'] > max(26.0, spacing * 1.3):
            j['boost'] = True
        direction = j['direction']
        if not direction or j['boost']:
            return 0
        row = self.floors[j['floor']]
        if direction > 0 and p['cx'] >= row['right'] - 3:
            return 0
        if direction < 0 and p['cx'] <= row['left'] + 3:
            return 0
        if age >= 2 and (p['cx'] - j['target']) * direction >= 0:
            return 0
        return 3 if direction > 0 else 4

    def _pending_action(self, p, f, distance):
        pending = self.pending
        age = self.now - pending['start']
        if f != pending['floor'] or abs(p['foot'] - pending['base']) > 6 or age > 12:
            self.pending = None
            return None
        if pending['kind'] == 'still':
            danger, threat = self._threat(p, 0.0, 0.0)
            if danger <= self._jump_lead() + 0.25:
                return self._start_jump(p, f, 0, 'bomb', None)
            if age >= 10:
                self.pending = None
                return None
            return 0
        direction = pending['direction']
        if pending['stage'] == 'prime':
            pending['stage'] = 'fire'
            return 3 if direction > 0 else 4
        return self._start_jump(p, f, direction, 'gap', pending['gap'])

    def _on_ladder(self, p):
        c = self.climb
        e = c['edge']
        c['age'] += 1
        upward = c['direction'] == 2
        destination = self.floors[e['u'] if upward else e['l']]['y'] + self.offset
        complete = p['foot'] <= destination + 1.5 if upward else p['foot'] >= destination - 1.5
        if complete:
            self.climb = None
            self.attempt = None
            return None
        c['stuck'] = c['stuck'] + 1 if abs(self.dy) < 0.4 else 0
        top = self.floors[e['u']]['y'] + self.offset
        bottom = self.floors[e['l']]['y'] + self.offset
        if abs(p['cx'] - e['x']) > 20 or p['foot'] > bottom + 10 or p['foot'] < top - 15 or c['stuck'] > 16 or c['age'] > 120:
            self.climb = None
            self.attempt = None
            return None
        if upward and destination + 4 < p['foot'] < destination + p['h'] + 14:
            arrival = (p['foot'] - destination) / max(1.0, self.climb_speed)
            if arrival < 4.5:
                for b in self.tracks:
                    if abs(b['vy']) > 2 or abs(b['y'] + b['h'] - self.floors[e['u']]['y']) > 10:
                        continue
                    radius = (p['w'] + b['w']) * 0.5 + 3
                    predicted = b['cx'] + b['vx'] * arrival
                    if abs(predicted - p['cx']) < radius:
                        if p['foot'] < destination + p['h'] + 4 and abs(b['cx'] - p['cx']) < radius + abs(b['vx']) * 1.3:
                            return 5
                        return 0
        return c['direction']
