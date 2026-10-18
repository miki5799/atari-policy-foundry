class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.previous = None
        self.target = None
        self.climbing = False
        self.blocked = 0
        self.trial = 0
        self.last_action = 0
        self.jump_age = 100
        self.jump_floor = None
        self.jump_direction = 0
        self.bombs = []
        self.wait_side = 1
        self.walk_direction = 0
        self.bomb_speed = 2
        self.jump_prepared = None
        self.jump_seen_air = False
        self.jump_probe = False
        self.roof_can_jump = None
        self.roof_retreat = False
        self.roof_descending = False
        self.roof_down_trial = 0
        self.roof_down_blocked = 0
        self.detour = 0
        self.detour_age = 0

    def _action(self, action):
        self.last_action = action
        if action in (3, 4):
            self.walk_direction = 1 if action == 3 else -1
        return int(action)

    def _begin_jump(self, floor, probe=False):
        self.jump_age = 0
        self.jump_floor = floor
        self.jump_seen_air = False
        self.jump_probe = probe
        self.detour = 0
        return self._action(1)

    def _forecast(self, bomb, time, levels):
        bx, by, category, vx, vy = bomb
        if vy:
            candidates = [level for level in levels if (level - by) * vy > 0]
            landing = min(candidates, key=lambda level: abs(level - by)) if candidates else by
            duration = abs((landing - by) / vy)
            if time <= duration:
                return bx, by + vy * time
            by = landing
            time -= duration
            index = min(range(len(levels)), key=lambda i: abs(levels[i] - by))
            vx = self.bomb_speed if (len(levels) - 1 - index) % 2 == 0 else -self.bomb_speed
        left, right = (20, 140) if by <= 60 else (12, 148)
        projected = bx + vx * time
        span = right - left
        phase = (projected - left) % (2 * span)
        return left + (phase if phase <= span else 2 * span - phase), by

    def _safe_ascent(self, aim, upper, lower, bombs, levels, delay):
        center = aim + 2
        duration = lower - upper
        for bomb in bombs:
            bx, by, category, vx, vy = bomb
            # A bomb crossing the ladder may roll past or take the ladder.
            # Wait until both of those possibilities clear the ascent.
            if abs(by - upper) <= 2 and not vy:
                for t in range(delay, delay + duration + 7):
                    fx, fy = self._forecast(bomb, t, levels)
                    if abs(fx - center) < 10:
                        return False
            for t in range(1, duration + 7):
                fx, fy = self._forecast(bomb, delay + t, levels)
                pf = max(upper, lower - t)
                if abs(fx - center) < 9 and abs(fy - pf) < 17:
                    return False
        return True

    def _roof_risk(self, px, x, goal, bombs, levels, descending=False):
        distance = abs(goal - px)
        direction = 1 if goal > px else -1
        for t in range(1, int(distance) + 19):
            fx = x + direction * min(t, distance)
            fy = 60 + (1 if descending else -1) * max(0, t - distance)
            for bomb in bombs:
                bx, by = self._forecast(bomb, t, levels)
                if abs(fx - bx) < 7 and abs(fy - by) < 16:
                    return t
        return 1000

    def _descend_roof(self, px, foot, dy):
        if foot >= 84:
            self.roof_retreat = False
            self.roof_descending = False
            self.target = None
            self.climbing = False
            self.blocked = 0
            self.trial = 0
            return None
        if self.last_action == 5 and dy > 0:
            self.roof_descending = True
        if self.roof_descending:
            return self._action(5)
        if self.last_action == 5 and not dy:
            self.roof_down_blocked += 1
            if self.roof_down_blocked >= 3:
                self.roof_down_trial += 1
                self.roof_down_blocked = 0
        offsets = (0, -1, 1, -2, 2, -3, 3)
        aim = 134 + offsets[self.roof_down_trial % len(offsets)]
        return self._action(5 if px == aim else 3 if px < aim else 4)

    def act(self, observation):
        objects = observation.get('objects', [])
        p = next((o for o in objects if o['category'] == 'Player'), None)
        if p is None:
            self.previous = None
            self.target = None
            self.climbing = False
            self.jump_floor = None
            self.jump_prepared = None
            self.roof_retreat = False
            self.walk_direction = 0
            self.detour = 0
            return self._action(0)
        px = p['x']
        x = px + p['width'] / 2
        foot = p['y'] + p['height']
        old = self.previous
        dx = x - old[0] if old else 0
        dy = foot - old[1] if old else 0
        self.previous = (x, foot)
        self.jump_age += 1
        platforms = [o for o in objects if o['category'] == 'Platform']
        ladders = [o for o in objects if o['category'] == 'Ladder']
        levels = sorted(set(o['y'] + 1 for o in platforms))
        if not levels:
            return self._action(2)
        floor = min(levels, key=lambda y: abs(y - foot))
        grounded = abs(floor - foot) < 2

        raw_bombs = []
        for o in objects:
            if o['category'] in ('Bomb', 'MagicBomb'):
                bx = o['x'] + o['width'] / 2
                by = o['y'] + o['height']
                raw_bombs.append((bx, by, o['category']))
        pairs = []
        for i, b in enumerate(raw_bombs):
            for j, old_bomb in enumerate(self.bombs):
                if b[2] == old_bomb[2]:
                    distance = abs(b[0] - old_bomb[0]) + abs(b[1] - old_bomb[1])
                    if distance <= max(16, self.bomb_speed * 5):
                        pairs.append((distance, i, j))
        assigned = {}
        used = set()
        for distance, i, j in sorted(pairs):
            if i not in assigned and j not in used:
                assigned[i] = self.bombs[j]
                used.add(j)
        bombs = []
        speeds = []
        for i, b in enumerate(raw_bombs):
            prior = assigned.get(i)
            vx, vy = (b[0] - prior[0], b[1] - prior[1]) if prior else (0, 0)
            bombs.append((*b, vx, vy))
            if not vy and 1 <= abs(vx) <= 16:
                speeds.append(abs(vx))
        if speeds:
            speeds.sort()
            self.bomb_speed = speeds[len(speeds) // 2]
        self.bombs = bombs

        # A jump keeps its original landing as its reference until it ends.
        if self.jump_floor is not None:
            if foot < self.jump_floor - 1:
                self.jump_seen_air = True
                if self.jump_probe:
                    self.roof_can_jump = True
            failed = self.jump_age >= 2 and not self.jump_seen_air and foot >= self.jump_floor
            if failed and self.jump_probe:
                self.roof_can_jump = False
            if failed or (self.jump_age > 2 and (foot >= self.jump_floor or abs(dy) > 16)):
                self.jump_floor = None
            elif self.jump_age < 32:
                # Let the native jump retain the direction chosen on takeoff.
                return self._action(0)
            else:
                self.jump_floor = None

        if self.jump_prepared is not None:
            prepared_floor = self.jump_prepared
            self.jump_prepared = None
            if grounded and floor == prepared_floor:
                return self._begin_jump(floor)

        if self.roof_retreat:
            retreat_action = self._descend_roof(px, foot, dy)
            if retreat_action is not None:
                return retreat_action

        if self.target is not None:
            tx, upper, lower = self.target
            if foot <= upper or foot > lower + 8:
                self.target = None
                self.climbing = False
                self.blocked = 0
                self.trial = 0
            elif self.last_action == 2 and dy < 0:
                self.climbing = True
                self.blocked = 0
        if self.climbing:
            self.walk_direction = 0
            self.detour = 0
            return self._action(2)

        if self.target is None:
            choices = []
            for ladder in ladders:
                lower = min(levels, key=lambda y: abs(y - (ladder['y'] + ladder['height'] + 3)))
                upper = min(levels, key=lambda y: abs(y - (ladder['y'] - 3)))
                if lower == floor and upper < lower:
                    if upper == levels[0]:
                        upper = min(upper, lower - 24)
                    tx = round(ladder['x'] + (ladder['width'] - p['width']) / 2)
                    if px > tx:
                        tx -= 1
                    # The observed running jump travels right. Choose a
                    # ladder whose route crosses any holes in that direction.
                    pieces = sorted((o for o in platforms if o['y'] + 1 == floor), key=lambda o: o['x'])
                    left_gaps = 0
                    if tx < px:
                        for a, b in zip(pieces, pieces[1:]):
                            edge = a['x'] + a['width']
                            if edge < b['x'] and tx < b['x'] and px > edge:
                                left_gaps += 1
                    choices.append((abs(tx - px) + 1000 * left_gaps, tx, upper, lower))
            if choices:
                _, tx, upper, lower = min(choices)
                self.target = (tx, upper, lower)
                self.trial = 0
                self.blocked = 0
                self.wait_side = 1 if tx < 40 else -1 if tx > 110 else (1 if px > tx else -1)
        if self.target is not None:
            tx, upper, lower = self.target
            if self.last_action == 2 and abs(dy) < .1:
                self.blocked += 1
                if self.blocked >= 3:
                    self.trial += 1
                    self.blocked = 0
            offsets = (0, -1, 1, -2, 2, -3, 3, -4, 4, -5, 5)
            aim = tx + offsets[self.trial % len(offsets)]
            if abs(px - aim) < .6:
                action = 2
            else:
                action = 3 if px < aim else 4
            if grounded and lower > levels[1] and abs(px - aim) <= 15:
                delay = int(abs(px - aim))
                if not self._safe_ascent(aim, upper, lower, bombs, levels, delay):
                    side = 1 if tx < 40 else -1 if tx > 110 else (1 if px > tx else -1 if px < tx else self.wait_side)
                    standby = tx + 12 * side
                    action = 3 if px < standby else 4 if px > standby else 0
        else:
            princess = next((o for o in objects if o['category'] == 'Princess'), None)
            tx = princess['x'] if princess else 76
            action = 3 if px < tx else 4 if px > tx else 2

        if grounded and floor == levels[1] and self.target is not None:
            if self.roof_can_jump is None:
                return self._begin_jump(floor, probe=True)
            if self.roof_can_jump is False and px > 85:
                goal = self.target[0]
                forward_risk = self._roof_risk(px, x, goal, bombs, levels)
                retreat_risk = self._roof_risk(px, x, 134, bombs, levels, descending=True)
                if forward_risk < 1000 and retreat_risk > forward_risk + 3:
                    self.roof_retreat = True
                    self.roof_descending = False
                    self.roof_down_trial = 0
                    self.roof_down_blocked = 0
                    return self._descend_roof(px, foot, dy)

        if self.detour:
            self.detour_age += 1
            if self.detour_age <= 28:
                action = 3 if self.detour > 0 else 4
            else:
                self.detour = 0

        jump = False
        gap_jump = False
        direction = 1 if action == 3 else -1 if action == 4 else 0
        if grounded and self.jump_age > 8 and direction and self.last_action == action:
            pieces = [o for o in platforms if o['y'] + 1 == floor]
            support = next((o for o in pieces if o['x'] <= x <= o['x'] + o['width']), None)
            if support:
                edge = support['x'] + support['width'] if direction > 0 else support['x']
                distance = direction * (edge - x)
                beyond = any(direction * (o['x'] + o['width'] / 2 - edge) > 0 for o in pieces)
                takeoff = 7 if direction > 0 else 4
                if beyond and 0 <= distance <= takeoff:
                    jump = True
                    gap_jump = True
        can_jump = floor > levels[1] or (floor == levels[1] and self.roof_can_jump is True)
        if grounded and self.jump_age > 8 and can_jump:
            for bx, by, category, vx, vy in bombs:
                relative = bx - x
                closing = self.walk_direction - vx
                if abs(by - foot) <= 3 and not vy:
                    collision_time = relative / closing if closing else 1000
                    trigger_time = 7 if abs(closing) <= 1.5 else 9.5
                    if 0 < collision_time <= trigger_time or abs(relative) < 6:
                        jump = True
        if grounded and not gap_jump and jump:
            travel = 13 * self.walk_direction
            landing = x + travel
            pieces = [o for o in platforms if o['y'] + 1 == floor]
            landing_low = landing - 1
            landing_high = landing + (4 if self.walk_direction < 0 else 2)
            safe_landing = any(o['x'] + 1 <= landing_low and landing_high <= o['x'] + o['width'] - 1 for o in pieces)
            if not safe_landing:
                jump = False
                # Move away from an oncoming bomb until a safe jump is possible.
                for bx, by, category, vx, vy in bombs:
                    relative = bx - x
                    closing = direction - vx
                    collision_time = relative / closing if closing else 1000
                    if abs(by - foot) < 4 and 0 < collision_time <= 6 and relative * direction > 0:
                        action = 4 if relative > 0 else 3
                        self.detour = -1 if relative > 0 else 1
                        self.detour_age = 0
                        break
        if jump:
            if self.walk_direction < 0 and self.last_action == 4:
                self.jump_prepared = floor
                return self._action(0)
            return self._begin_jump(floor)
        return self._action(action)
