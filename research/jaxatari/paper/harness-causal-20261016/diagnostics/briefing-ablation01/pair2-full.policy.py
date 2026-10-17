class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.t = 0
        self.prev_step = None
        self.prev_p = None
        self.prev_mode = 'absent'
        self.last_action = 0
        self.vx = 0.0
        self.vy = 0.0
        self.speed = 3.0
        self.climb_speed = 2.5
        self.air_speed = 0.0
        self.jump_steps = 7.0
        self.jump_height = 14.0
        self.bomb_speed = 2.0
        self.offset = 0.0
        self.offset_samples = 0
        self.geometry_key = None
        self.floors = []
        self.ladders = []
        self.outgoing = []
        self.spacing = 26.0
        self.floor = None
        self.target = None
        self.jump = None
        self.climb = None
        self.cooldown = -1
        self.blocks = {}
        self.tracks = []
        self.missing = 0
        self.stall = 0
        self.last_bonus = None
        self.princess_x = 80.0

    def act(self, observation):
        try:
            return int(self._act(observation))
        except Exception:
            self.jump = None
            self.climb = None
            self.target = None
            self.prev_p = None
            self.prev_mode = 'absent'
            self.last_action = 2
            return 2

    def _clear_motion(self):
        self.floor = None
        self.target = None
        self.jump = None
        self.climb = None
        self.cooldown = -1
        self.stall = 0

    def _finish(self, action, p, mode=None):
        action = int(action)
        self.prev_p = p
        self.prev_step = self.t
        self.last_action = action
        if mode is None:
            mode = 'air' if self.jump is not None else 'climb' if self.climb is not None else 'ground'
        self.prev_mode = mode
        return action

    def _geometry(self, platforms, raw_ladders):
        key = (tuple(sorted((o['x'], o['y'], o['width'], o['height']) for o in platforms)),
               tuple(sorted((o['x'], o['y'], o['width'], o['height']) for o in raw_ladders)))
        if key == self.geometry_key or not platforms:
            return
        old_y = None
        if self.floor is not None and self.floor < len(self.floors):
            old_y = self.floors[self.floor]['y']
        groups = []
        for x, y, w, h in sorted(key[0], key=lambda a: (a[1], a[0])):
            if w <= 0:
                continue
            if groups and abs(y - groups[-1]['y']) <= 2:
                groups[-1]['segments'].append((float(x), float(x + w)))
            else:
                groups.append({'y': float(y), 'segments': [(float(x), float(x + w))]})
        for f in groups:
            merged = []
            for a, b in sorted(f['segments']):
                if merged and a <= merged[-1][1] + 1:
                    merged[-1] = (merged[-1][0], max(b, merged[-1][1]))
                else:
                    merged.append((a, b))
            f['segments'] = merged
        self.floors = groups
        self.outgoing = [[] for _ in groups]
        self.ladders = []
        if len(groups) > 1:
            distances = sorted(groups[i + 1]['y'] - groups[i]['y'] for i in range(len(groups) - 1))
            self.spacing = distances[len(distances) // 2]
        seen = set()
        for x, y, w, h in key[1]:
            if h <= 0 or len(groups) < 2:
                continue
            center_y = y + h * 0.5
            best = None
            for i in range(len(groups) - 1):
                for j in range(i + 1, len(groups)):
                    uy, ly = groups[i]['y'], groups[j]['y']
                    score = abs(uy - y) + abs(ly - (y + h))
                    score += 0.25 * abs((ly - uy) - h)
                    if center_y < uy - 3 or center_y > ly + 3:
                        score += 60
                    if best is None or score < best[0]:
                        best = (score, i, j)
            if best is None:
                continue
            _, top, bottom = best
            if center_y < groups[top]['y'] - 8 or center_y > groups[bottom]['y'] + 8:
                continue
            cx = x + w * 0.5
            for upper in range(top, bottom):
                lower = upper + 1
                identity = (round(cx, 2), upper, lower)
                if identity in seen:
                    continue
                seen.add(identity)
                idx = len(self.ladders)
                self.ladders.append({'x': cx, 'w': float(w), 'top': upper, 'bottom': lower})
                self.outgoing[lower].append(idx)
        self.geometry_key = key
        self.target = None
        self.blocks = {}
        self.climb = None
        self.jump = None
        if old_y is not None and groups:
            self.floor = min(range(len(groups)), key=lambda i: abs(groups[i]['y'] - old_y))
        else:
            self.floor = None

    def _update_tracks(self, objects):
        bombs = []
        for o in objects:
            if o['category'] in ('Bomb', 'MagicBomb'):
                bombs.append({'x': o['x'] + o['width'] * 0.5,
                              'y': o['y'] + o['height'] * 0.5,
                              'w': float(o['width']), 'h': float(o['height']),
                              'kind': o['category']})
        pairs = []
        for i, old in enumerate(self.tracks):
            dt = max(1, self.t - old['step'])
            if dt > 3:
                continue
            px = old['x'] + old['vx'] * dt
            py = old['y'] + old['vy'] * dt
            limit = max(20.0, 8.0 * dt)
            for j, b in enumerate(bombs):
                if old['kind'] != b['kind']:
                    continue
                dx, dy = b['x'] - px, b['y'] - py
                cost = dx * dx + 1.2 * dy * dy
                if cost <= limit * limit:
                    pairs.append((cost, i, j))
        used_old, used_new = set(), set()
        result = []
        for _, i, j in sorted(pairs):
            if i in used_old or j in used_new:
                continue
            used_old.add(i)
            used_new.add(j)
            old, b = self.tracks[i], bombs[j]
            dt = max(1, self.t - old['step'])
            vx = (b['x'] - old['x']) / dt
            vy = (b['y'] - old['y']) / dt
            if old['age'] > 1:
                if vx * old['vx'] >= 0:
                    vx = 0.7 * vx + 0.3 * old['vx']
                if vy * old['vy'] >= 0:
                    vy = 0.7 * vy + 0.3 * old['vy']
            b.update(vx=vx, vy=vy, age=old['age'] + 1, step=self.t)
            if abs(vy) < 0.8 and 0.3 < abs(vx) < 8:
                self.bomb_speed = 0.92 * self.bomb_speed + 0.08 * abs(vx)
            result.append(b)
        for j, b in enumerate(bombs):
            if j not in used_new:
                b.update(vx=0.0, vy=0.0, age=1, step=self.t)
                result.append(b)
        for i, old in enumerate(self.tracks):
            if i not in used_old and self.t - old['step'] <= 2:
                result.append(old)
        self.tracks = result[-80:]

    def _supported(self, floor, x, margin=2.0):
        if floor is None or not 0 <= floor < len(self.floors):
            return False
        return any(a - margin <= x <= b + margin for a, b in self.floors[floor]['segments'])

    def _nearest_floor(self, p):
        if not self.floors:
            return None
        x, foot = p[0], p[1]
        scores = []
        for i, f in enumerate(self.floors):
            score = abs(foot - self.offset - f['y'])
            if not self._supported(i, x, 4):
                score += 7
            scores.append(score)
        best = min(range(len(scores)), key=lambda i: scores[i])
        if self.floor is not None and self.floor < len(scores):
            if scores[self.floor] <= scores[best] + 2 and scores[self.floor] <= 7:
                return self.floor
        return best

    def _safe_x(self, floor, x, width):
        choices = []
        for a, b in self.floors[floor]['segments']:
            lo, hi = a + width * 0.5 + 1, b - width * 0.5 - 1
            if hi < lo:
                lo = hi = (a + b) * 0.5
            choices.append(max(lo, min(hi, x)))
        return min(choices, key=lambda v: abs(v - x)) if choices else max(5, min(155, x))

    def _range(self):
        velocity = self.air_speed if self.air_speed > 0.5 else self.speed
        return max(10.0, min(70.0, velocity * self.jump_steps))

    def _horizontal_cost(self, floor, a, b):
        cost = abs(b - a) / max(0.7, self.speed)
        lo, hi = sorted((a, b))
        segments = self.floors[floor]['segments']
        reach = self._range()
        for j in range(len(segments) - 1):
            gl, gr = segments[j][1], segments[j + 1][0]
            if hi > gl + 0.5 and lo < gr - 0.5:
                width = gr - gl
                cost += 5.0 + width * 0.12
                if width > reach - 3:
                    cost += 25 + (width - reach + 3) * 6
        if not self._supported(floor, b, 6):
            cost += 15
        return cost

    def _route(self, floor, x, width):
        reachable = {floor}
        stack = [floor]
        while stack:
            f = stack.pop()
            for idx in self.outgoing[f]:
                top = self.ladders[idx]['top']
                if top not in reachable:
                    reachable.add(top)
                    stack.append(top)
        goal = min(reachable)
        gx = self._safe_x(goal, self.princess_x, width)
        memo = {}

        def future(f, px):
            key = (f, px)
            if key in memo:
                return memo[key]
            if f == goal:
                value = self._horizontal_cost(f, px, gx)
            else:
                value = 100000.0
                for idx in self.outgoing[f]:
                    l = self.ladders[idx]
                    climb = (self.floors[f]['y'] - self.floors[l['top']]['y']) / max(0.5, self.climb_speed)
                    v = self._horizontal_cost(f, px, l['x']) + climb + 1.5
                    v += future(l['top'], l['x'])
                    block = self.blocks.get(idx)
                    if block is not None and block[0] > self.t:
                        v += min(50, 9 * block[1])
                    value = min(value, v)
            memo[key] = value
            return value

        if floor == goal:
            self.target = None
            return gx, None
        choices = []
        for idx in self.outgoing[floor]:
            l = self.ladders[idx]
            climb = (self.floors[floor]['y'] - self.floors[l['top']]['y']) / max(0.5, self.climb_speed)
            cost = self._horizontal_cost(floor, x, l['x']) + climb + 1.5 + future(l['top'], l['x'])
            block = self.blocks.get(idx)
            if block is not None and block[0] > self.t:
                cost += min(50, 9 * block[1])
            surface = self.floors[floor]['y']
            for b in self.tracks:
                if b['step'] == self.t and abs(b['y'] + b['h'] * 0.5 - surface) < 9:
                    if abs(b['x'] - l['x']) < 13:
                        cost += 3.5
            choices.append((cost, idx))
        if not choices:
            return gx, None
        choices.sort()
        best_cost, best_idx = choices[0]
        for cost, idx in choices:
            if idx == self.target and cost <= best_cost + 2.5:
                best_idx = idx
                break
        self.target = best_idx
        return self.ladders[best_idx]['x'], best_idx

    def _next_gap(self, floor, x, direction, target):
        if floor is None or not direction:
            return None
        segments = self.floors[floor]['segments']
        gaps = []
        for i in range(len(segments) - 1):
            left, right = segments[i][1], segments[i + 1][0]
            if right - left < 1.5:
                continue
            if direction > 0 and x < right and target > left + 0.5:
                gaps.append((left - x, left, right))
            elif direction < 0 and x > left and target < right - 0.5:
                gaps.append((x - right, right, left))
        return min(gaps, key=lambda g: max(-1, g[0])) if gaps else None

    def _safe_step(self, floor, p, direction):
        nx = p[0] + direction * self.speed * 1.2
        if nx < p[2] * 0.5 + 1 or nx > 159 - p[2] * 0.5:
            return False
        for a, b in self.floors[floor]['segments']:
            if a + 0.5 <= p[0] <= b - 0.5 and a + 0.5 <= nx <= b - 0.5:
                return True
        return False

    @staticmethod
    def _axis_interval(distance, velocity, radius):
        if abs(velocity) < 0.00001:
            return (-100000.0, 100000.0) if abs(distance) <= radius else None
        a = (-radius - distance) / velocity
        b = (radius - distance) / velocity
        return (min(a, b), max(a, b))

    def _danger(self, p, action):
        pvx = self.speed if action == 3 else -self.speed if action == 4 else 0.0
        pvy = -self.climb_speed if action == 2 else 0.0
        horizon = max(3.5, self.jump_steps * 0.3 + 1)
        earliest = None
        for b in self.tracks:
            if b['step'] != self.t:
                continue
            bvx, bvy = b['vx'], b['vy']
            if b['age'] == 1 and abs(b['x'] - p[0]) < 35:
                bvx = -self.bomb_speed if b['x'] > p[0] else self.bomb_speed
            ix = self._axis_interval(b['x'] - p[0], bvx - pvx, max(1.0, (p[2] + b['w']) * 0.5 - 0.5))
            iy = self._axis_interval(b['y'] - (p[1] - p[3] * 0.5), bvy - pvy, max(1.0, (p[3] + b['h']) * 0.5 - 1.0))
            if ix is None or iy is None:
                continue
            entry = max(0.0, ix[0], iy[0])
            exit_time = min(horizon, ix[1], iy[1])
            if entry <= exit_time:
                if earliest is None or entry < earliest[0]:
                    earliest = (entry, b, bvx, bvy)
        return earliest

    def _running_direction(self):
        if self.last_action == 3 and self.vx > 0.15:
            return 1
        if self.last_action == 4 and self.vx < -0.15:
            return -1
        return 0

    def _start_jump(self, p, purpose):
        self.climb = None
        self.jump = {'start': self.t, 'x': p[0], 'foot': p[1],
                     'floor': self.floor, 'dir': self._running_direction(),
                     'purpose': purpose, 'seen': False, 'rise': 0.0, 'stable': 0}
        return 1

    def _advance_jump(self, p):
        j = self.jump
        if j is None:
            return None
        age = self.t - j['start']
        rise = j['foot'] - p[1]
        j['rise'] = max(j['rise'], rise)
        if rise > 1.0:
            j['seen'] = True
        near = self._nearest_floor(p)
        error = abs(p[1] - self.offset - self.floors[near]['y']) if near is not None else 1000
        if error <= 2.5 and abs(self.vy) < 0.6 and self._supported(near, p[0], 2):
            j['stable'] += 1
        else:
            j['stable'] = 0
        normal_landing = (j['seen'] and age >= 3 and near == j['floor'] and
                          rise <= 2.5 and self.vy >= -0.25 and error <= 3)
        other_landing = (j['seen'] and age >= 2 and near != j['floor'] and j['stable'] >= 2)
        if normal_landing or other_landing:
            if normal_landing and j['rise'] > 3 and 3 <= age <= 16:
                self.jump_steps = 0.75 * self.jump_steps + 0.25 * age
                self.jump_height = 0.75 * self.jump_height + 0.25 * j['rise']
                velocity = abs(p[0] - j['x']) / max(1, age)
                if j['dir'] and 0.5 < velocity < 10:
                    self.air_speed = velocity if self.air_speed < 0.5 else 0.7 * self.air_speed + 0.3 * velocity
            self.floor = near
            self.jump = None
            self.target = None
            self.cooldown = self.t
            return None
        if not j['seen'] and age >= 3:
            self.jump = None
            self.cooldown = self.t + 2
            return None
        if age > 19 or (age > 3 and p[1] > j['foot'] + 12):
            self.jump = None
            self.floor = near
            return None
        direction = j['dir']
        if not direction:
            return 0
        if p[0] < p[2] * 0.5 + 2 or p[0] > 158 - p[2] * 0.5:
            return 0
        if j['purpose'] == 'bomb' and j['floor'] is not None:
            landing_x = j['x'] + direction * self._range()
            if not self._supported(j['floor'], landing_x, -1):
                gap = self._next_gap(j['floor'], p[0], direction, p[0] + direction * self._range())
                if gap is not None and 0 <= gap[0] <= self.speed * 1.5:
                    return 0
        if self.vy > 0 and rise < max(3.0, self.jump_height * 0.25):
            gap = self._next_gap(j['floor'], p[0], direction, p[0] + direction * self.speed * 2)
            if gap is not None and 0 < gap[0] < self.speed * 1.3:
                return 0
        return 3 if direction > 0 else 4

    def _begin_climb(self, idx, p):
        self.climb = {'idx': idx, 'start': self.t, 'best': p[1], 'progress': self.t, 'initial': p[1]}
        return 2

    def _advance_climb(self, p):
        c = self.climb
        if c is None:
            return None
        if c['idx'] >= len(self.ladders):
            self.climb = None
            return None
        l = self.ladders[c['idx']]
        upper_y = self.floors[l['top']]['y'] + self.offset
        age = self.t - c['start']
        if p[1] < c['best'] - 0.2:
            c['best'] = p[1]
            c['progress'] = self.t
        progress = c['initial'] - c['best']
        arrived = p[1] <= upper_y + 1.0
        arrived = arrived or (progress > 4 and abs(p[1] - upper_y) < 5 and abs(self.vy) < 0.4)
        if arrived and age >= 1:
            self.floor = l['top']
            self.blocks.pop(c['idx'], None)
            self.climb = None
            self.target = None
            return None
        if abs(p[0] - l['x']) > max(13, p[2] + l['w']):
            self.climb = None
            return None
        span = self.floors[l['bottom']]['y'] - self.floors[l['top']]['y']
        limit = max(20, span / max(0.5, self.climb_speed) * 3 + 8)
        if self.t - c['progress'] >= (5 if progress > 3 else 3) or age > limit:
            idx = c['idx']
            old = self.blocks.get(idx, (0, 0))
            count = old[1] + 1
            self.blocks[idx] = (self.t + 45, count)
            self.climb = None
            if progress > 3:
                self.floor = self._nearest_floor(p)
            delta = l['x'] - p[0]
            if abs(delta) > 0.8:
                return 3 if delta > 0 else 4
            return 3 if count % 2 else 4
        return 2

    def _fallback(self, p, objects):
        choices = []
        for o in objects:
            if o['category'] == 'Ladder' and o['y'] < p[1] - 3:
                cx = o['x'] + o['width'] * 0.5
                score = abs(cx - p[0]) + abs(o['y'] + o['height'] - p[1]) * 2
                choices.append((score, cx))
        if choices:
            _, x = min(choices)
            if abs(x - p[0]) > 3:
                return 3 if x > p[0] else 4
        return 2

    def _act(self, observation):
        step = observation['episode_step']
        if self.prev_step is not None and step <= self.prev_step:
            self.reset()
        self.t = step
        objects = observation['objects']
        platforms = [o for o in objects if o['category'] == 'Platform']
        raw_ladders = [o for o in objects if o['category'] == 'Ladder']
        self._geometry(platforms, raw_ladders)
        self._update_tracks(objects)
        player = None
        bonus = None
        for o in objects:
            category = o['category']
            if category == 'Player':
                player = o
            elif category == 'Princess':
                self.princess_x = o['x'] + o['width'] * 0.5
            elif category == 'BonusPoints':
                bonus = o['value']
        if player is None:
            self.missing += 1
            if self.missing >= 2:
                self._clear_motion()
                self.prev_p = None
            self.prev_step = self.t
            self.prev_mode = 'absent'
            self.last_action = 0
            if bonus is not None:
                self.last_bonus = bonus
            return 0
        p = (player['x'] + player['width'] * 0.5,
             float(player['y'] + player['height']),
             float(player['width']), float(player['height']))
        if self.missing >= 2:
            self._clear_motion()
            self.prev_p = None
        self.missing = 0
        dt = max(1, self.t - self.prev_step) if self.prev_step is not None else 1
        self.vx = (p[0] - self.prev_p[0]) / dt if self.prev_p is not None else 0.0
        self.vy = (p[1] - self.prev_p[1]) / dt if self.prev_p is not None else 0.0
        teleport = False
        if self.prev_p is not None:
            teleport = p[1] - self.prev_p[1] > max(18, self.spacing * 0.8)
            if bonus is not None and self.last_bonus is not None:
                teleport = teleport or (bonus > self.last_bonus + 100 and p[1] > self.prev_p[1] + 8)
        if teleport:
            self._clear_motion()
            self.blocks = {}
            self.vx = self.vy = 0.0
        if bonus is not None:
            self.last_bonus = bonus
        if abs(self.vx) + abs(self.vy) < 0.3 and self.last_action != 0:
            self.stall += 1
        else:
            self.stall = 0
        if not teleport and self.prev_mode == 'ground' and self.last_action in (3, 4):
            direction = 1 if self.last_action == 3 else -1
            velocity = self.vx * direction
            if abs(self.vy) < 0.6 and max(0.4, self.speed * 0.45) < velocity < 10:
                self.speed = 0.8 * self.speed + 0.2 * velocity
        if self.prev_mode == 'climb' and self.last_action == 2 and abs(self.vx) < 2:
            if 0.3 < -self.vy < 9:
                self.climb_speed = 0.8 * self.climb_speed + 0.2 * (-self.vy)
        if not self.floors:
            return self._finish(self._fallback(p, objects), p)
        if self.jump is None and self.climb is None and abs(self.vy) < 0.4:
            candidates = [(abs(p[1] - f['y']), i) for i, f in enumerate(self.floors) if self._supported(i, p[0], 3)]
            if candidates:
                _, i = min(candidates)
                difference = p[1] - self.floors[i]['y']
                if abs(difference) <= max(10, p[3] * 0.65):
                    if self.offset_samples < 2:
                        self.offset = difference
                    else:
                        self.offset = 0.9 * self.offset + 0.1 * difference
                    self.offset_samples += 1
        if self.jump is not None:
            action = self._advance_jump(p)
            if action is not None:
                return self._finish(action, p)
        if self.climb is not None:
            action = self._advance_climb(p)
            if action is not None:
                return self._finish(action, p)
        self.floor = self._nearest_floor(p)
        floor = self.floor
        target_x, ladder_idx = self._route(floor, p[0], p[2])
        delta = target_x - p[0]
        tolerance = max(2.2, min(4.5, self.speed * 0.6))
        if ladder_idx is not None:
            tolerance = max(2.2, min(tolerance, self.ladders[ladder_idx]['w'] * 0.5 + 0.5))
        if abs(delta) <= tolerance:
            action = 2 if ladder_idx is not None else 2
        else:
            action = 3 if delta > 0 else 4
        direction = 1 if action == 3 else -1 if action == 4 else 0
        if direction:
            gap = self._next_gap(floor, p[0], direction, target_x)
            if gap is not None:
                distance, edge, far_edge = gap
                width = abs(far_edge - edge)
                reach = self._range()
                lead = max(1.0, min(reach * 0.4, (reach - width) * 0.48))
                if distance <= lead + self.speed * 0.65:
                    running = self._running_direction() == direction
                    if self.t >= self.cooldown:
                        if running or distance <= 0:
                            return self._finish(self._start_jump(p, 'gap'), p)
                        if distance <= self.speed * 1.2:
                            reverse = -direction
                            if self._safe_step(floor, p, reverse):
                                return self._finish(3 if reverse > 0 else 4, p)
                        return self._finish(action, p)
        danger = self._danger(p, action)
        if danger is not None:
            time, bomb, bvx, bvy = danger
            lead = max(1.6, min(3.5, self.jump_steps * 0.30 + bomb['h'] * 0.025))
            falling = bvy > max(1.2, abs(bvx) * 1.25)
            if falling and time <= 2.6:
                away = -1 if bomb['x'] >= p[0] else 1
                if self._safe_step(floor, p, away):
                    escape = 3 if away > 0 else 4
                    alternate = self._danger(p, escape)
                    if alternate is None or alternate[0] > time + 0.35:
                        return self._finish(escape, p)
            if time <= lead:
                if floor != 0 and self.t >= self.cooldown:
                    running = self._running_direction()
                    if running:
                        landing = p[0] + running * self._range()
                        if not self._supported(floor, landing, -1) and time > 1.1:
                            return self._finish(0, p)
                    return self._finish(self._start_jump(p, 'bomb'), p)
                if floor == 0 and time < 1.6:
                    away = -1 if bomb['x'] >= p[0] else 1
                    if self._safe_step(floor, p, away):
                        return self._finish(3 if away > 0 else 4, p)
        if action == 2 and ladder_idx is not None:
            return self._finish(self._begin_climb(ladder_idx, p), p)
        if self.stall > 15 and direction and floor != 0 and self.t >= self.cooldown:
            return self._finish(self._start_jump(p, 'unstick'), p)
        return self._finish(action, p)
