"""Object-based Donkey Kong navigation with timed jumps and hazard prediction."""


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.stage = 0
        self.phase = 'move'
        self.last = None
        self.still = 0
        self.climb_start = None
        self.climb_ticks = 0
        self.jump_until = -1
        self.targets = [106, 78, 86, 66, 106, 76, 62]
        self.note = None
        self.lives = None
        self.mode = 'barrel'
        self.old_fires = {}
        self.held_hammer = False
        self.jump_action = 1

    def act(self, observation):
        objects = observation['objects']
        step = observation['episode_step']
        groups = {}
        for obj in objects:
            groups.setdefault(obj['category'], []).append(obj)
        # Ladder layouts distinguish the two screens without hidden game state.
        mode = 'rivet' if any(o['x'] == 40 for o in groups.get('Ladder', [])) else 'barrel'
        lives = groups.get('Lives', [{}])[0].get('value')
        if ('PlayerScore' in groups or self.mode != mode or
                (self.lives is not None and lives < self.lives)):
            self.reset()
            self.lives = lives
            self.mode = mode
            if mode == 'rivet':
                self.targets = [40, 116, 40, 116, 40]
            return 1
        self.lives = lives
        if 'Player' not in groups:
            return 1
        p = groups['Player'][0]
        x, y = p['x'], p['y']
        pos = (x, y)
        self.still = self.still + 1 if self.last == pos else 0
        self.last = pos
        fires = []
        for b in groups.get('Fireball', []):
            old_x = self.old_fires.get(b['y'], b['x'])
            delta = b['x'] - old_x
            vx = 2 if delta > 0 else -2 if delta < 0 else 0
            fires.append((b, vx))
        self.old_fires = {b['y']:b['x'] for b in groups.get('Fireball', [])}
        hammer = groups.get('Hammer', [])
        resting_x = 78 if mode == 'rivet' else 39
        if not hammer:
            self.held_hammer = False
        elif any(h['x'] != resting_x or h['y'] != 68 for h in hammer):
            self.held_hammer = True

        if step < self.jump_until:
            return self.jump_action

        ground = self.ground(self.stage, x)
        if self.phase == 'move' and y < ground - 2:
            return 0
        if abs(y - ground) < 2:
            for b in groups.get('Barrel', []) + groups.get('Fireball', []):
                if abs(b['x'] - x) <= 11 and abs(b['y'] - ground - 9) <= 4:
                    self.jump_until = step + 9
                    self.jump_action = 1
                    self.note = ('jump', self.stage, pos, (b['x'], b['y']))
                    return 1

        if self.phase == 'climb':
            self.climb_ticks += 1
            # Stay above the lower fireball while waiting below the upper one.
            if (mode == 'rivet' and self.stage == 3 and y < ground-4
                    and abs(y-self.ground(self.stage+1,x)) >= 2):
                for b, vx in fires:
                    if abs(b['y'] - ground + 19) > 3:
                        continue
                    remaining = int((y - self.ground(self.stage+1,x))*0.75)+4
                    first = max(0, int((y-b['y']-7)*0.75)-2)
                    if any(abs(self.project_fire(b['x'],vx,t)-x)<12
                           for t in range(first,remaining)):
                        self.note = ('hold-ladder-fire',self.stage,pos,(b['x'],b['y'],vx))
                        return 5 if y < b['y']+14 else 0
            if (self.still >= 2 and self.climb_start - y > 7 and
                    abs(y - self.ground(self.stage + 1, x)) < 2):
                self.stage += 1
                self.phase = 'move'
                self.still = 0
            elif self.climb_ticks > 8 and self.climb_start - y <= 2 and mode == 'barrel':
                alternatives = {0:70, 1:46, 2:62, 3:46, 4:106}
                self.targets[self.stage] = alternatives.get(self.stage, 76)
                self.phase = 'move'
            else:
                self.note = ('climb', self.stage, pos)
                return 2

        target = self.targets[min(self.stage, len(self.targets)-1)]
        if mode == 'rivet' and self.stage in (2,3):
            # Clear the left rivet, then jump back over the opened gap.
            row_y = 155 - 28*self.stage + 17
            left_present = any(r['x']==52 and r['y']==row_y for r in groups.get('Rivet',[]))
            if left_present:
                self.note = ('inner-left-rivet',self.stage,pos)
                if x > 51:
                    return 4
                return 3
            if x <= 52:
                safe = all(abs(self.project_on_row(b,vx,9,groups)-x-12)>=13
                           for b,vx in fires if abs(b['y']-ground-9)<=3)
                if safe:
                    self.note = ('cross-left-gap',self.stage,pos)
                    self.jump_action = 0
                    self.jump_until = step+8
                    return 11
                self.note = ('wait-gap-fire',self.stage,pos)
                self.jump_action = 1
                self.jump_until = step+9
                return 1
            if self.stage == 2:
                target = 60
        self.note = ('move', self.stage, pos, target)
        if x < target - 1:
            return 3
        if x > target:
            return 4
        if self.held_hammer:
            self.note = ('wait-hammer', self.stage, pos)
            return 0
        for b in groups.get('Barrel', []):
            direction = 1 if self.stage % 2 else -1
            if (abs(b['y'] - ground - 9) <= 5 and
                    0 < (x - b['x']) * direction < 28):
                self.note = ('wait-entry', pos, (b['x'], b['y']))
                return 0
            upper_ground = self.ground(self.stage + 1, x)
            upper_direction = 1 if (self.stage + 1) % 2 else -1
            if (-28 <= b['y'] - upper_ground <= 12 and
                    (-11 < (x - b['x']) * upper_direction < 46)):
                self.note = ('wait-upper-barrel', self.stage, pos, (b['x'],b['y']))
                return 0
        if self.mode == 'rivet':
            for b, vx in fires:
                relative_y = b['y'] - ground
                times = range(0, 8) if abs(relative_y - 9) <= 3 else range(8, 24)
                if abs(relative_y - 9) > 3 and abs(relative_y + 19) > 3:
                    continue
                for t in times:
                    bx = self.project_fire(b['x'], vx, t)
                    if abs(bx - x) < 11:
                        self.note = ('wait-fire-climb', self.stage, pos, (b['x'],b['y'],vx))
                        return 0
        if self.stage == 4:
            for b in groups.get('Barrel', []):
                if 48 <= b['y'] <= 56 and target - 45 <= b['x'] <= target + 8:
                    self.note = ('wait-top-barrel', pos, (b['x'], b['y']))
                    return 0
                if abs(b['x'] - target) <= 8 and 52 < b['y'] < ground + 10:
                    self.note = ('retreat-falling', pos, (b['x'], b['y']))
                    return 4
        self.phase = 'climb'
        self.climb_start = y
        self.climb_ticks = 0
        self.still = 0
        return 2

    def explain(self):
        return self.note

    def ground(self, stage, x):
        # Walking heights estimated from observed player positions.
        if self.mode == 'rivet':
            return 155 - 28 * stage
        if stage == 0:
            return 176
        if stage == 1:
            return 148 + (x - 32) / 12
        if stage == 2:
            return 127 - (x - 32) / 12
        if stage == 3:
            return 92 + (x - 32) / 12
        if stage == 4:
            return 71 - (x - 32) / 12
        if stage == 5:
            return 43
        return 17

    def project_fire(self, x, vx, t):
        value = x - 32 + vx * t
        value = value % 176
        if value > 88:
            value = 176 - value
        return value + 32

    def project_on_row(self, b, vx, t, groups):
        rivets = groups.get('Rivet',[])
        ry = b['y'] + 8
        left = not any(r['x']==52 and r['y']==ry for r in rivets)
        right = not any(r['x']==104 and r['y']==ry for r in rivets)
        lo,hi=32,120
        if left:
            if b['x']<52:
                hi=52
            else:
                lo=52
        if right:
            if b['x']>104:
                lo=104
            else:
                hi=104
        span=hi-lo
        q=(b['x']-lo+vx*t)%(2*span)
        return lo+q if q<=span else hi-(q-span)
