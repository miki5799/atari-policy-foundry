"""Geometric climbing policy for the public King Kong object observations."""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.tick = 0
        self.previous = None
        self.previous_bombs = []
        self.last_action = 0
        self.walk_speed = 3.0
        self.foot_offset = 0.0
        self.offset_samples = []
        self.ladder = None
        self.climb_started = False
        self.climb_wait = 0
        self.align_tries = {}
        self.jump = None
        self.jump_cooldown = 0
        self.missing = 0
        self.still = 0
        self.last_score = None
        self.score_age = 0
        self.last_jump_tick = -100
        self.best_foot = 1000
        self.progress_age = 0
        self.good_alignment = {}
        self.apex_time = 2.5
        self.air_time = 7
        self.calibrated = False
        self.calibration_tries = 0
        self.floor_calibrated = False
        self.farm_until = 0

    @staticmethod
    def _box(obj):
        x, y = obj['x'], obj['y']
        w, h = obj['width'], obj['height']
        return (x + w * .5, y + h, w, h, x, y)

    @staticmethod
    def _geometry(objects):
        rows = []
        for o in sorted((o for o in objects if o['category'] == 'Platform'),
                        key=lambda o: o['y']):
            if o['width'] < 2:
                continue
            y = float(o['y'])
            if rows and abs(rows[-1][0] - y) <= 3:
                rows[-1][1].append((o['x'], o['x'] + o['width']))
            else:
                rows.append([y, [(o['x'], o['x'] + o['width'])]])
        for row in rows:
            segments = []
            for left, right in sorted(row[1]):
                if segments and left <= segments[-1][1] + 1:
                    segments[-1] = (segments[-1][0], max(right, segments[-1][1]))
                else:
                    segments.append((left, right))
            row[1] = segments
        ladders = []
        if rows:
            for o in objects:
                if o['category'] != 'Ladder' or o['height'] < 4:
                    continue
                top = min(range(len(rows)), key=lambda i: abs(rows[i][0] - o['y']))
                bottom = min(range(len(rows)),
                             key=lambda i: abs(rows[i][0] - o['y'] - o['height']))
                if top == bottom:
                    # Short visible rungs need not extend to the floor edges.
                    middle = o['y'] + o['height']*.5
                    above = [i for i in range(len(rows)) if rows[i][0] < middle]
                    below = [i for i in range(len(rows)) if rows[i][0] >= middle]
                    if above and below:
                        top, bottom = above[-1], below[0]
                if top < bottom:
                    ladders.append((o['x'] + o['width'] * .5, top, bottom,
                                    o['width'], o['y'], o['y'] + o['height']))
        return rows, ladders

    def _bombs(self, objects):
        bombs = []
        old = list(self.previous_bombs)
        for o in objects:
            if o['category'] not in ('Bomb', 'MagicBomb'):
                continue
            x, bottom, w, h, _, y = self._box(o)
            candidates = [(abs(x-b[0]) + abs(y-b[1]) * 1.5, i, b)
                          for i, b in enumerate(old) if b[6] == o['category']]
            vx = vy = 0.0
            known = False
            if candidates:
                distance, index, b = min(candidates)
                if distance < 30:
                    old.pop(index)
                    vx, vy = x-b[0], y-b[1]
                    known = True
            bombs.append((x, y, w, h, vx, vy, o['category'], known))
        self.previous_bombs = bombs
        return bombs

    @staticmethod
    def _gaps(row, x, target):
        segments = row[1]
        gaps = []
        lo, hi = sorted((x, target))
        for a, b in zip(segments, segments[1:]):
            if a[1] < hi and b[0] > lo:
                gaps.append((a[1], b[0]))
        return gaps

    def _target(self, floor, x, rows, ladders, princess_x, bombs):
        # Acyclic shortest path: horizontal travel followed by a ladder ascent.
        memo = {}

        def cost(f, at):
            key = (f, at)
            if key in memo:
                return memo[key]
            choices = [l for l in ladders if l[2] == f]
            if not choices:
                result = abs(at-princess_x) if f == 0 else 250 + f*100
            else:
                result = min(abs(at-l[0]) + 12*len(self._gaps(rows[f], at, l[0]))
                             + 1.4*(rows[f][0]-rows[l[1]][0]) + cost(l[1], l[0])
                             for l in choices)
            memo[key] = result
            return result

        candidates = []
        for l in ladders:
            if l[2] != floor:
                continue
            penalty = 0
            for b in bombs:
                if abs(b[1]+b[3]-rows[floor][0]) < 12 and abs(b[0]-l[0]) < 12:
                    penalty += 8
            key = (round(l[0]), round(rows[l[2]][0]))
            attempts = self.align_tries.get(key, 0)
            penalty += min(attempts // 8, 6)*12
            total = abs(x-l[0]) + 12*len(self._gaps(rows[floor], x, l[0]))
            total += 1.4*(rows[floor][0]-rows[l[1]][0]) + cost(l[1], l[0]) + penalty
            candidates.append((total, l))
        return min(candidates, key=lambda item: item[0])[1] if candidates else None

    def _danger(self, p, bombs, move, floor_y):
        px, bottom, pw, ph, _, py = p
        pv = move*self.walk_speed
        for bx, by, bw, bh, vx, vy, category, known in bombs:
            future_y = by + max(0, vy)*2
            if by > bottom + 7 or future_y + bh < py - 8:
                continue
            if abs(future_y+bh-floor_y) > 22 and abs(future_y+bh-bottom) > 17:
                continue
            delta = bx-px
            rel = vx-pv
            radius = max(3.0, (pw+bw)*.3)
            if not known:
                if abs(delta) < radius + 3:
                    return True
                continue
            approaching = delta*rel < 0
            if abs(delta) < radius+2:
                return True
            if approaching:
                # Aim to pass the bomb at the measured apex, rather than
                # taking off as soon as it enters a broad safety radius.
                time = abs(delta)/max(.1, abs(rel))
                if time <= max(1.25, self.apex_time+.5):
                    return True
        return False

    def _return(self, action):
        self.last_action = int(action)
        if action == 1:
            self.last_jump_tick = self.tick
        return int(action)

    def act(self, observation):
        self.tick += 1
        self.score_age += 1
        self.jump_cooldown = max(0, self.jump_cooldown-1)
        objects = observation.get('objects', ())
        players = [o for o in objects if o['category'] == 'Player']
        bombs = self._bombs(objects)
        for o in objects:
            if o['category'] == 'PlayerScore':
                score = o.get('value')
                if score != self.last_score:
                    self.last_score, self.score_age = score, 0
        if not players:
            self.missing += 1
            if self.missing >= 3:
                self.previous = None
                self.ladder = None
                self.jump = None
                self.climb_started = False
                self.still = 0
                self.best_foot = 1000
                self.progress_age = 0
                self.floor_calibrated = False
            return self._return(2)
        self.missing = 0
        p = self._box(players[0])
        x, bottom, width, height, left, top = p
        previous = self.previous
        dx = x-previous[0] if previous else 0
        dy = bottom-previous[1] if previous else 0
        if previous and abs(dx) < 0.1 and abs(dy) < 0.1:
            self.still += 1
        else:
            self.still = 0
        if (previous and self.last_action in (3, 4) and abs(dy) < 1
                and .5 <= abs(dx) <= 8):
            self.walk_speed = .75*self.walk_speed + .25*abs(dx)
        self.previous = p
        rows, ladders = self._geometry(objects)
        if not rows:
            # Startup animations may not yet contain the level geometry.
            return self._return(2)
        if previous and (abs(dx) > 45 or dy > 25):
            self.ladder = None
            self.jump = None
            self.climb_started = False
            self.best_foot = 1000
            self.progress_age = 0
            self.farm_until = 0
            self.floor_calibrated = False
        if (not self.floor_calibrated and self.still >= 2
                and bottom > rows[-1][0]-35):
            # A new life begins on the lowest floor. This establishes the
            # sprite-to-floor offset without assuming collision-box anchors.
            self.foot_offset = bottom-rows[-1][0]
            self.offset_samples = [self.foot_offset]*5
            self.floor_calibrated = True
        foot = bottom-self.foot_offset
        self.progress_age += 1
        if foot < self.best_foot-6:
            self.best_foot = foot
            self.progress_age = 0
        floor = min(range(len(rows)), key=lambda i: abs(rows[i][0]-foot))
        floor_y = rows[floor][0]
        if (previous and abs(dy) < .1 and self.jump is None
                and not self.climb_started and abs(bottom-floor_y) <= 7
                and any(a-2 <= x <= b+2 for a, b in rows[floor][1])):
            self.offset_samples.append(bottom-floor_y)
            self.offset_samples = self.offset_samples[-41:]
            self.foot_offset = sorted(self.offset_samples)[len(self.offset_samples)//2]
            foot = bottom-self.foot_offset
        princess = next((o for o in objects if o['category'] == 'Princess'), None)
        princess_x = princess['x'] + princess['width']*.5 if princess else 80.0

        if self.jump is not None:
            j = self.jump
            j['age'] += 1
            if 'base' not in j:
                j['base'] = previous[1] if previous else bottom
                j['minimum'] = j['base']
                j['peak_age'] = 1
                j['stable'] = 0
            if bottom < j['minimum']:
                j['minimum'] = bottom
                j['peak_age'] = j['age']
            if bottom < j['base'] - 1:
                j['rose'] = True
            j['stable'] = j['stable']+1 if abs(dy) < .1 else 0
            same_floor = bottom >= j['base']-1 and dy >= 0
            boosted = bottom < j['base']-8 and j['stable'] >= 2
            finished = j['age'] >= 2 and j['rose'] and (same_floor or boosted)
            failed = j['age'] >= 4 and not j['rose'] and abs(dy) < .1
            if finished or failed or j['age'] > 22:
                if finished and not boosted:
                    self.apex_time = max(1, min(7, j['peak_age']))
                    self.air_time = max(3, min(18, j['age']))
                if j.get('calibration'):
                    self.calibration_tries += 1
                    self.calibrated = bool(j['rose']) or self.calibration_tries >= 2
                self.jump = None
                self.jump_cooldown = 2
                self.ladder = None
                self.climb_started = False
            else:
                direction = j['direction']
                if direction > 0 and x > 151:
                    direction = -1
                elif direction < 0 and x < 9:
                    direction = 1
                return self._return(3 if direction > 0 else 4 if direction < 0 else 0)

        # Measure a standing jump once, in the startup's relatively quiet
        # period. The policy learns takeoff timing from observations alone.
        if not self.calibrated and self.jump_cooldown == 0:
            if self.still >= 2 and self.last_action == 0:
                self.jump = {'age': 0, 'floor_y': floor_y, 'direction': 0,
                             'rose': False, 'base': bottom, 'minimum': bottom,
                             'peak_age': 1, 'stable': 0, 'calibration': True}
                self.ladder = None
                self.climb_started = False
                return self._return(1)
            return self._return(0)

        if self.ladder is not None and self.climb_started:
            l = self.ladder
            upper_y = rows[l[1]][0] if l[1] < len(rows) else l[4]
            if foot <= upper_y+4 and abs(dy) < .1:
                self.ladder = None
                self.climb_started = False
                self.climb_wait = 0
            elif self.still < 12 and foot > upper_y-8:
                return self._return(2)
            else:
                self.ladder = None
                self.climb_started = False

        # Resume an ascent even after a boost or an interrupted climb.
        between = abs(foot-floor_y) > 7
        if between and abs(dy) <= 9:
            possible = [l for l in ladders
                        if abs(x-l[0]) <= max(6, l[3]*.5+2)
                        and rows[l[1]][0]-5 < foot < rows[l[2]][0]+5]
            if possible:
                self.ladder = min(possible, key=lambda l: abs(x-l[0]))
                self.climb_started = True
                return self._return(2)

        farming = (floor > 0 or len(rows) == 1) and (
            self.progress_age > 90 or self.tick < self.farm_until)
        if farming and self.farm_until <= self.tick:
            self.farm_until = self.tick+100
        if farming and self.progress_age < 3:
            farming = False
            self.farm_until = 0
        target = None if farming else self._target(floor, x, rows, ladders, princess_x, bombs)
        if target is None and not farming and ladders and floor > 0:
            # Prefer a visible ladder over a terminal target if its floor was
            # ambiguous. The attachment height is more informative than a row
            # whose artwork may sit several pixels above the walking surface.
            choices = [l for l in ladders
                       if l[4] < foot-8 and abs(l[5]-foot) < 23]
            if choices:
                target = min(choices, key=lambda l: abs(l[5]-foot)*3+abs(l[0]-x))
        if farming:
            a, b = max(rows[floor][1], key=lambda segment:
                       (segment[1]-segment[0])-abs((segment[0]+segment[1])*.5-x)*.2)
            goal = min(max(80, a+10), b-10) if b-a >= 22 else (a+b)*.5
            self.ladder = None
            self.climb_started = False
        elif target is None:
            goal = princess_x
        else:
            key = (round(target[0]), round(rows[target[2]][0]))
            attempt = self.align_tries.get(key, 0)
            # Try nearby alignments if the renderer's anchor differs from the
            # actual ladder attachment point. Crossing the target is sufficient.
            offsets = (0, -2, 2, -4, 4, -6, 6, -8, 8, -10, 10)
            preferred = self.good_alignment.get(round(target[0]), 0)
            goal = target[0] + preferred + offsets[attempt % len(offsets)]
        tolerance = max(1.5, self.walk_speed*.55)
        crossed = previous and (previous[0]-goal)*(x-goal) <= 0 and abs(dx) < 9
        aligned = abs(x-goal) <= tolerance or (crossed and abs(x-goal) < self.walk_speed)
        move = 0 if aligned else 1 if goal > x else -1

        if target is not None and aligned:
            if self.ladder is None or self.ladder[:3] != target[:3]:
                self.ladder = target
                self.climb_wait = 0
            if self.last_action == 2 and dy < -.1:
                self.climb_started = True
                self.good_alignment[round(target[0])] = x-target[0]
                return self._return(2)
            self.climb_wait += 1
            if self.climb_wait > 6:
                self.align_tries[key] = self.align_tries.get(key, 0)+1
                self.climb_wait = 0
                self.ladder = None
            else:
                # A bomb at the foot is best cleared before starting the climb.
                if (floor > 0 and self.jump_cooldown == 0
                        and self._danger(p, bombs, 0, floor_y)):
                    self.jump = {'age': 0, 'floor_y': floor_y, 'direction': 0, 'rose': False}
                    return self._return(1)
                return self._return(2)

        if move:
            need_jump = False
            for a, b in self._gaps(rows[floor], x, goal):
                edge = a if move > 0 else b
                distance = (edge-x)*move
                reach = self.walk_speed*self.air_time + width*.5
                margin = max(2, min(self.walk_speed*1.6, (reach-(b-a))*.4))
                if -2 <= distance <= margin:
                    need_jump = True
            if floor > 0 and self._danger(p, bombs, move, floor_y):
                need_jump = True
            if (floor > 0 and not farming and self.progress_age > 100
                    and self.tick-self.last_jump_tick > 18):
                # A stalled route may be a missed gap or a different ladder
                # attachment. Running jumps also provide a route via magic bombs.
                need_jump = True
            if need_jump and self.jump_cooldown == 0:
                # A running jump needs a preceding movement command.
                action = 3 if move > 0 else 4
                if self.last_action == action or dx*move > .5:
                    self.jump = {'age': 0, 'floor_y': floor_y,
                                 'direction': move, 'rose': False}
                    self.ladder = None
                    return self._return(1)
            return self._return(3 if move > 0 else 4)
        if target is None:
            # Reaching the highest reachable platform normally advances the
            # level. UP also handles the final ladder during anchor uncertainty.
            threatened = self._danger(p, bombs, 0, floor_y)
            if ((floor > 0 or len(rows) == 1) and self.jump_cooldown == 0
                    and threatened):
                if self.last_action in (3, 4):
                    return self._return(0)
                self.jump = {'age': 0, 'floor_y': floor_y,
                             'direction': 0, 'rose': False}
                return self._return(1)
            return self._return(0 if farming else 2)
        return self._return(2)
