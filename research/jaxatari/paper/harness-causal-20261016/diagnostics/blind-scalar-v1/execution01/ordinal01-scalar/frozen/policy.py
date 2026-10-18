"""Navigation and obstacle avoidance using only public object observations."""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.t = 0
        self.previous = None
        self.last_action = 0
        self.speed = 3.0
        self.climb_speed = 2.0
        self.foot_offset = 0.0
        self.offset_samples = 0
        self.bombs = []
        self.climb = None
        self.flight = None
        self.target = None
        self.target_floor = None
        self.target_age = 0
        self.failed_alignments = {}
        self.jump_cooldown = 0
        self.walk_direction = 0
        self.absent = 0
        self.stuck = 0
        self.last_score = None
        self.last_bonus = None
        self.deaths = 0
        self.jump_lead = 3.0
        self.jump_range = 26.0
        self.jump_duration = 8.0
        self.running_jump_samples = 0
        self.warmup_done = False
        self.parking = None
        self.parking_floor = None
        self.ladder_offset = None
        self.raw_ladders = []
        self.route_penalties = {}

    @staticmethod
    def _box(obj):
        return (float(obj.get('x', 0)), float(obj.get('y', 0)),
                float(obj.get('width', 0)), float(obj.get('height', 0)))

    @staticmethod
    def _merge(intervals):
        out = []
        for left, right in sorted(intervals):
            if out and left <= out[-1][1] + 1:
                out[-1][1] = max(out[-1][1], right)
            else:
                out.append([left, right])
        return out

    def _geometry(self, objects):
        raw = []
        ladders = []
        for o in objects:
            cat = o.get('category')
            if cat == 'Platform':
                x, y, w, h = self._box(o)
                if w > 0:
                    raw.append((y, x, x + w, h))
            elif cat == 'Ladder':
                x, y, w, h = self._box(o)
                if h > 0:
                    ladders.append((x + w / 2, y, y + h, w))
        rows = []
        for y, x, right, h in sorted(raw):
            if rows and abs(y - rows[-1]['y']) <= 3:
                rows[-1]['segments'].append((x, right))
            else:
                rows.append({'y': y, 'segments': [(x, right)]})
        for row in rows:
            row['segments'] = self._merge(row['segments'])
            row['ladders'] = []
        for x, top, bottom, width in ladders:
            middle = (top + bottom) / 2
            above = [i for i, r in enumerate(rows) if r['y'] < middle]
            below = [i for i, r in enumerate(rows) if r['y'] >= middle]
            if above and below:
                upper, lower = above[-1], below[0]
                if upper < lower:
                    rows[lower]['ladders'].append((x, upper, top, bottom, width))
        self.raw_ladders = []
        for x, top, bottom, width in ladders:
            if rows:
                upper = min(range(len(rows)), key=lambda i: abs(rows[i]['y'] - top))
                self.raw_ladders.append((x, upper, top, bottom, width))
        return rows

    @staticmethod
    def _ladder_key(ladder):
        return (round(ladder[0], 1), round(ladder[2], 1), round(ladder[3], 1))

    def _available_ladders(self, rows, floor, feet):
        candidates = list(rows[floor]['ladders'])
        offset = self.ladder_offset if self.ladder_offset is not None else 0.0
        tolerance = 9 if self.ladder_offset is not None else 17
        for ladder in self.raw_ladders:
            if (abs(ladder[3] + offset - feet) <= tolerance
                    and ladder[2] < feet - 6 and ladder not in candidates):
                candidates.append(ladder)
        return candidates

    def _track_bombs(self, objects):
        current = []
        unused = set(range(len(self.bombs)))
        for o in objects:
            if o.get('category') not in ('Bomb', 'MagicBomb'):
                continue
            x, y, w, h = self._box(o)
            cx, foot = x + w / 2, y + h
            best = None
            best_dist = 999.0
            for i in unused:
                old = self.bombs[i]
                if old['kind'] != o['category']:
                    continue
                d = abs(cx - old['x'] - old['vx']) + abs(foot - old['y'] - old['vy'])
                if d < best_dist and abs(cx - old['x']) < 18 and abs(foot - old['y']) < 22:
                    best, best_dist = i, d
            vx, vy = 0.0, 0.0
            if best is not None:
                old = self.bombs[best]
                unused.remove(best)
                vx, vy = cx - old['x'], foot - old['y']
                if abs(vx) < 0.01:
                    vx = old['vx'] * .35
                if abs(vy) < 0.01:
                    vy = old['vy'] * .2
            current.append({'x': cx, 'y': foot, 'w': w, 'h': h,
                            'vx': vx, 'vy': vy, 'kind': o['category']})
        self.bombs = current

    @staticmethod
    def _travel_cost(row, start, end):
        cost = abs(end - start)
        lo, hi = sorted((start, end))
        segs = row['segments']
        for a, b in zip(segs, segs[1:]):
            left, right = a[1], b[0]
            if left < hi and right > lo:
                width = right - left
                cost += 8 + width * width / 8
        return cost

    def _choose_ladder(self, rows, floor, cx, goal_x, feet):
        cache = {}

        def best_from(i, start):
            key = (i, start)
            if key in cache:
                return cache[key]
            best = (i, self._travel_cost(rows[i], start, goal_x), None)
            for lad in rows[i]['ladders']:
                x, upper, top, bottom, width = lad
                high, tail, _ = best_from(upper, x)
                cost = (self._travel_cost(rows[i], start, x)
                        + (rows[i]['y'] - rows[upper]['y']) * 1.3 + tail)
                candidate = (high, cost, lad)
                if candidate[:2] < best[:2]:
                    best = candidate
            cache[key] = best
            return best

        chosen = None
        ranking = None
        candidates = self._available_ladders(rows, floor, feet)
        failures = {}
        for ladder in candidates:
            key = self._ladder_key(ladder)
            failures[key] = sum(v for (k, pos), v in self.failed_alignments.items() if k == key)
        if any(failures[self._ladder_key(lad)] < 6 for lad in candidates):
            candidates = [lad for lad in candidates if failures[self._ladder_key(lad)] < 6]
        for lad in candidates:
            x, upper, top, bottom, width = lad
            high, tail, _ = best_from(upper, x)
            cost = self._travel_cost(rows[floor], cx, x) + tail
            expected_offset = self.ladder_offset if self.ladder_offset is not None else 0.0
            cost += abs(bottom + expected_offset - feet) * 2
            # A bomb crossing the entrance makes another ladder attractive.
            for bomb in self.bombs:
                if abs(bomb['y'] - feet) < 12 and abs(bomb['x'] - x) < 17:
                    cost += 18
            failed = failures[self._ladder_key(lad)]
            cost += min(180, failed * 15)
            cost += self.route_penalties.get(self._ladder_key(lad), 0)
            candidate = (high, cost)
            if ranking is None or candidate < ranking:
                ranking, chosen = candidate, lad
        return chosen

    def _ground_threat(self, cx, feet, pw, direction, movement):
        earliest = 999.0
        danger = None
        pvx = direction * movement
        for b in self.bombs:
            # Ground jumps clear rolling bombs; avoid jumping into high bombs.
            if not feet - 11 <= b['y'] <= feet + 9:
                if not (b['vy'] > 0 and feet - 24 < b['y'] < feet - 11):
                    continue
            dx = b['x'] - cx
            relative = pvx - b['vx']
            margin = max(3.5, (pw + b['w']) / 2 - 1)
            if abs(dx) < margin + 1:
                hit = 0.0
            elif dx * relative > 0 and abs(relative) > .1:
                # Put the bomb's center under the apex of the jump. Triggering
                # an apex interval before first sprite overlap lands too early.
                hit = abs(dx) / abs(relative)
            elif abs(b['vx']) < .1 and abs(dx) <= margin + 8:
                hit = 2.0
            else:
                continue
            if b['y'] < feet - 11:
                arrival = (feet - 7 - b['y']) / max(.1, b['vy'])
                if abs(arrival - hit) > 2:
                    continue
            if hit < earliest:
                earliest, danger = hit, b
        return earliest, danger

    def _parking_place(self, rows, floor, cx, pw):
        def margin(row, x):
            return max((min(x - a, b - x) for a, b in row['segments'] if a <= x <= b),
                       default=-30)

        best = None
        candidates = [cx] + list(range(12, 149, 2))
        for x in candidates:
            if margin(rows[floor], x) < pw / 2 + 2:
                continue
            cost = self._travel_cost(rows[floor], cx, x) * .8
            for upper in range(floor):
                room = margin(rows[upper], x)
                cost += max(0, pw / 2 + 3 - room) * 2 / (floor - upper)
            # Leave room for bombs to approach from either side.
            cost += max(0, 16 - x) + max(0, x - 144)
            candidate = (cost, abs(x - cx), x)
            if best is None or candidate < best:
                best = candidate
        return best[2] if best is not None else cx

    @staticmethod
    def _next_gap(row, cx, direction):
        segs = row['segments']
        if direction > 0:
            for a, b in zip(segs, segs[1:]):
                if b[0] >= cx and a[1] >= cx - 5:
                    return a[1] - cx, b[0] - a[1]
        elif direction < 0:
            for a, b in reversed(list(zip(segs, segs[1:]))):
                if a[1] <= cx and b[0] <= cx + 5:
                    return cx - b[0], b[0] - a[1]
        return None

    def _return(self, action, cx, feet):
        self.previous = (cx, feet)
        self.last_action = int(action)
        return int(action)

    def _start_jump(self, cx, feet, floor, direction):
        self.flight = {'start': self.t, 'floor': floor, 'feet': feet,
                       'x': cx, 'direction': direction, 'rose': False,
                       'stable': 0, 'minimum': feet, 'apex_age': 1, 'apex_end': 1}
        self.jump_cooldown = 4
        self.climb = None
        return self._return(1, cx, feet)

    def act(self, observation):
        self.t += 1
        objects = observation.get('objects', [])
        players = [o for o in objects if o.get('category') == 'Player']
        if not players:
            self.absent += 1
            if self.absent == 3:
                if self.previous is not None:
                    self.deaths += 1
                self.previous = None
                self.climb = None
                self.flight = None
                self.target = None
                self.parking = None
                self.bombs = []
                self.failed_alignments = {}
            self.last_action = 0
            return 0
        self.absent = 0
        player = max(players, key=lambda p: p.get('width', 0) * p.get('height', 0))
        px, py, pw, ph = self._box(player)
        cx, feet = px + pw / 2, py + ph
        dx, dy = 0.0, 0.0
        if self.previous is not None:
            dx, dy = cx - self.previous[0], feet - self.previous[1]
            if abs(dx) > 24 or abs(dy) > 45:
                self.climb = None
                self.flight = None
                self.target = None
                self.parking = None
                dx, dy = 0.0, 0.0
        if self.last_action in (3, 4) and .4 < abs(dx) < 10 and abs(dy) < 1:
            self.speed = self.speed * .65 + abs(dx) * .35
            if not self.running_jump_samples:
                self.jump_range = self.speed * self.jump_duration
        if self.last_action == 2 and -8 < dy < -.2:
            self.climb_speed = self.climb_speed * .7 - dy * .3
        if self.last_action in (3, 4) and abs(dx) < .1 and abs(dy) < .1:
            self.stuck += 1
        else:
            self.stuck = 0
        if self.jump_cooldown:
            self.jump_cooldown -= 1
        self._track_bombs(objects)
        rows = self._geometry(objects)
        if not rows:
            return self._return(2, cx, feet)
        floor = min(range(len(rows)), key=lambda i: abs(rows[i]['y'] + self.foot_offset - feet))
        ground_y = rows[floor]['y'] + self.foot_offset
        on_floor = abs(feet - ground_y) <= 4
        if (self.climb is None and self.flight is None and abs(dy) < .1
                and abs(feet - rows[floor]['y']) < 12):
            offset = feet - rows[floor]['y']
            if self.offset_samples == 0:
                self.foot_offset = offset
            else:
                self.foot_offset = .85 * self.foot_offset + .15 * offset
            self.offset_samples += 1
            ground_y = rows[floor]['y'] + self.foot_offset
            on_floor = abs(feet - ground_y) <= 4

        if self.flight is not None:
            flight = self.flight
            age = self.t - flight['start']
            if feet < flight['feet'] - 2 or dy < -1:
                flight['rose'] = True
            if feet < flight['minimum']:
                flight['minimum'] = feet
                flight['apex_age'] = age
                flight['apex_end'] = age
            elif feet == flight['minimum']:
                flight['apex_end'] = age
            stable = on_floor and abs(dy) < .6
            flight['stable'] = flight['stable'] + 1 if stable else 0
            landed = (flight['rose'] and on_floor and dy >= -.1 and age >= 3
                      and ((floor == flight['floor']
                            and (abs(feet - flight['feet']) <= 1 or flight['stable'] >= 1))
                           or flight['stable'] >= 2))
            failed = age >= 3 and not flight['rose'] and abs(dy) < .1
            if landed or failed or age > 32:
                if (landed and floor == flight['floor'] and age <= 28
                        and abs(feet - flight['feet']) < 5):
                    self.jump_duration = float(age)
                    if flight['direction'] and abs(cx - flight['x']) > 8:
                        self.jump_range = .65 * self.jump_range + .35 * abs(cx - flight['x'])
                        self.running_jump_samples += 1
                    elif not self.running_jump_samples:
                        self.jump_range = self.speed * self.jump_duration
                    apex = (flight['apex_age'] + flight['apex_end']) / 2
                    self.jump_lead = max(1.5, min(9.0, apex))
                self.flight = None
                self.jump_cooldown = 1
                self.target = None
            else:
                direction = flight['direction']
                action = 3 if direction > 0 else 4 if direction < 0 else 0
                return self._return(action, cx, feet)

        if self.climb is not None:
            climb = self.climb
            age = self.t - climb['start']
            if dy < -.2:
                if not climb['moving']:
                    offset = climb['feet'] - climb['bottom']
                    if self.ladder_offset is None:
                        self.ladder_offset = offset
                    else:
                        self.ladder_offset = .8 * self.ladder_offset + .2 * offset
                climb['moving'] = True
                climb['still'] = 0
            elif abs(dy) < .2:
                climb['still'] += 1
            # Continue until upward motion has actually reached its stop.
            if climb['moving'] and climb['still'] < 3 and age < 65:
                return self._return(2, cx, feet)
            if not climb['moving'] and age < 3:
                return self._return(2, cx, feet)
            if not climb['moving']:
                key = (climb['key'], round(cx))
                self.failed_alignments[key] = self.failed_alignments.get(key, 0) + 1
            self.climb = None
            self.target = None

        if not self.warmup_done and floor > 0 and on_floor and abs(dy) < .2:
            safe = any(a + pw / 2 + 2 <= cx <= b - pw / 2 - 2
                       for a, b in rows[floor]['segments'])
            if safe:
                if self.previous is None or self.last_action != 0 or abs(dx) > .1:
                    return self._return(0, cx, feet)
                self.warmup_done = True
                return self._start_jump(cx, feet, floor, 0)

        princess = [o for o in objects if o.get('category') == 'Princess']
        goal_x = 80.0
        if princess:
            gx, gy, gw, gh = self._box(princess[0])
            goal_x = gx + gw / 2

        bonus = next((o.get('value') for o in objects if o.get('category') == 'BonusPoints'), None)
        farm = floor > 1 and (bonus is None or bonus > 250)

        self.target_age += 0 if farm else 1
        available = self._available_ladders(rows, floor, feet)
        if self.target is not None and self.target_age > 110:
            key = self._ladder_key(self.target)
            self.route_penalties[key] = self.route_penalties.get(key, 0) + 60
        if not farm and (self.target is None or self.target_floor != floor
                or self.target not in available or self.target_age > 110):
            self.target = self._choose_ladder(rows, floor, cx, goal_x, feet)
            self.target_floor = floor
            self.target_age = 0
        target = self.target
        tx = target[0] if target else goal_x
        if farm:
            if (self.parking is None or self.parking_floor != floor
                    or not any(a + pw / 2 <= self.parking <= b - pw / 2
                               for a, b in rows[floor]['segments'])):
                self.parking = self._parking_place(rows, floor, cx, pw)
                self.parking_floor = floor
            target = None
            tx = self.parking
        difference = tx - cx
        direction = 1 if difference > .5 else -1 if difference < -.5 else 0
        tolerance = max(1.5, min(3.5, self.speed * .55 + .5))
        aligned = abs(difference) <= tolerance
        if target and abs(difference) <= 2 * self.speed + 4:
            # Search both sides when nominal sprite centers do not line up with
            # the ladder's native capture point. Avoid a two-position cycle.
            key = self._ladder_key(target)
            trials = []
            for n in range(-3, 4):
                position = cx + n * self.speed
                error = abs(position - tx)
                if error <= max(6, self.speed * 1.7):
                    attempts = self.failed_alignments.get((key, round(position)), 0)
                    cost = attempts * 100 + error + abs(n) * self.speed * .15
                    trials.append((cost, abs(n), n))
            if trials:
                n = min(trials)[2]
                aligned = n == 0
                if n:
                    direction = 1 if n > 0 else -1

        approach_dir = 0 if aligned else direction
        threat_time, bomb = self._ground_threat(cx, feet, pw, approach_dir, self.speed)
        gap = self._next_gap(rows[floor], cx, approach_dir)
        gap_jump = False
        if gap is not None:
            distance, width = gap
            lead = max(3.5, min(self.jump_range * .45,
                                (self.jump_range - width) * .5) + self.speed * .4)
            gap_jump = distance <= lead and distance >= -5
        bomb_jump = threat_time <= self.jump_lead + .5
        # The highest floor has no jump; the rescue route takes priority there.
        can_jump = floor > 0 and self.jump_cooldown == 0
        if can_jump and (gap_jump or bomb_jump) and (on_floor or abs(dy) < .2):
            jump_direction = approach_dir
            if gap_jump:
                # Running jumps inherit walking direction, so establish it first.
                if self.last_action not in (3, 4) or dx * direction < .2:
                    action = 3 if direction > 0 else 4
                    self.walk_direction = direction
                    return self._return(action, cx, feet)
            elif aligned:
                jump_direction = 0
                if abs(dx) > .5:
                    return self._return(0, cx, feet)
            return self._start_jump(cx, feet, floor, jump_direction)

        if target and aligned:
            self.climb = {'x': tx, 'floor': floor, 'start': self.t,
                          'moving': False, 'still': 0, 'feet': feet,
                          'bottom': target[3], 'key': self._ladder_key(target)}
            return self._return(2, cx, feet)
        if aligned and target is None:
            return self._return(0 if farm else 2, cx, feet)
        if self.stuck >= 5 and can_jump:
            self.stuck = 0
            return self._start_jump(cx, feet, floor, direction)
        if direction:
            self.walk_direction = direction
            return self._return(3 if direction > 0 else 4, cx, feet)
        return self._return(2, cx, feet)
