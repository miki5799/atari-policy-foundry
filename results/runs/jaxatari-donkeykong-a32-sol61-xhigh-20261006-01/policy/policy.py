"""Standalone observation-based Donkey Kong navigation and hazard avoidance."""

class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.stage = 0
        self.lives = None
        self.mode = None
        self.rlevel = 1
        self.rclimb = None
        self.rtarget = None
        self.rdirection = 0
        self.fireballs = {}
        self.velocities = {}
        self.rclimbing = False
        self.bclimbing = False
        self.barrels = []
        self.bmotions = []
        self.held_hammer = False
        self.rivet_screens = 0
        self.rivet_wait = 0

    def act(self, observation):
        objects = observation['objects']
        self.track_barrels(objects)
        current = {o['y']: o['x'] for o in objects if o['category'] == 'Fireball'}
        for fy, fx in current.items():
            dx = fx - self.fireballs.get(fy, fx)
            if dx:
                self.velocities[fy] = 2 if dx > 0 else -2
        self.fireballs = current
        p = next((o for o in objects if o['category'] == 'Player'), None)
        lives = next((o['value'] for o in objects if o['category'] == 'Lives'), None)
        if lives != self.lives:
            self.stage = 0
            self.rlevel = 1
            self.rclimb = None
            self.rtarget = None
            self.rclimbing = False
            self.bclimbing = False
            self.held_hammer = False
            self.lives = lives
        if not any(o['category'] == 'BonusPoints' for o in objects):
            self.stage = 0
            return 1
        if p is None:
            return 1
        x, y = p['x'], p['y']
        mode = 'rivet' if any(o['category'] == 'Ladder' and o['x'] == 40 for o in objects) else 'barrel'
        if mode != self.mode:
            self.stage = 0
            self.rlevel = 1
            self.rclimb = None
            self.rtarget = None
            self.rclimbing = False
            self.bclimbing = False
            self.held_hammer = False
            self.mode = mode
            if mode == 'rivet':
                self.rivet_screens += 1
                # Pause on the safe bottom ramp to improve later fireball timing.
                self.rivet_wait = 83 if self.rivet_screens >= 4 else 0
        hammer = next((o for o in objects if o['category'] == 'Hammer'), None)
        if hammer is None:
            self.held_hammer = False
        elif hammer['x'] != (78 if mode == 'rivet' else 39):
            self.held_hammer = True
        if self.held_hammer:
            return self.hammer_action(objects, x, y, hammer)
        if mode == 'rivet':
            if self.rivet_wait > 0:
                self.rivet_wait -= 1
                return 0
            return self.rivet_action(objects, x, y)
        targets = [(106, 154), (78, 123), (86, 96), (66, 68), (106, 43), (76, 18)]
        while self.stage < len(targets) and y <= targets[self.stage][1]:
            self.stage += 1
            self.bclimbing = False
        target = targets[min(self.stage, len(targets)-1)][0]
        if x < target - 1:
            action = 3
        elif x > target:
            action = 4
        else:
            if self.bclimbing:
                return 2
            source = [176, 152, 123, 95, 65, 43, 18][min(6, self.stage)]
            goal = targets[min(self.stage, len(targets)-1)][1]
            if y < source - 1:
                return self.barrel_local(x, y, 0, target)
            if not self.barrel_safe_climb(x, source, goal):
                return self.barrel_local(x, y, 0, target)
            self.bclimbing = True
            return 2
        return self.barrel_local(x, y, action, target)

    @staticmethod
    def player_ground(x, row):
        if row == 0:
            return 176
        if row == 1:
            return round(145.3+x/12)
        if row == 2:
            return round(129.7-x/12)
        if row == 3:
            return round(89.3+x/12)
        if row == 4:
            return round(73.4-x/12)
        if row == 5:
            return 43
        return 18

    def barrel_local(self, x, y, base, target):
        row = min(6, self.stage)
        jumping = y < self.player_ground(x,row)-2
        forecasts = []
        for motion in self.bmotions:
            if y-40 <= motion[1] <= y+20:
                forecasts.extend(self.barrel_paths(motion, 9, x-24, x+24))
        def risk(action):
            vx = (4/3 if action == 3 else -4/3 if action == 4 else 0)
            if jumping:
                vx = 0
            total = 0
            for t, states in forecasts:
                px = max(32,min(120,x+vx*t))
                py = self.player_ground(px,row) - (5 if action == 1 else 0)
                if any(abs(bx-px) <= 9 and abs(by-py) <= 10 for bx,by,rr,ff in states):
                    total += 1
            return total
        choices = [base, 1, 0, 4, 3]
        if jumping:
            choices = [0, 1]
        scored = [(risk(a),i,a) for i,a in enumerate(choices)]
        return min(scored)[2]

    def hammer_action(self, objects, x, y, hammer):
        enemies = [b for b in objects if b['category'] in ('Barrel','Fireball')
                   and abs(b['y']-(y+9)) <= 3]
        if not enemies:
            return 0
        enemy = min(enemies, key=lambda b: abs(b['x']-x))
        if abs(enemy['x']-x) > 30:
            return 0
        left = enemy['x'] < x
        facing_left = hammer['x'] < x
        if left != facing_left:
            return 4 if left else 3
        return 1

    @staticmethod
    def barrel_y(x, row):
        if row == 5:
            return 52
        if row == 4:
            return 82.7 - x/12
        if row == 3:
            return 98.3 + x/12
        if row == 2:
            return 138.7 - x/12
        if row == 1:
            return 155.3 + x/12
        return 185

    def track_barrels(self, objects):
        motions = []
        used = set()
        for b in objects:
            if b['category'] != 'Barrel':
                continue
            x, y = b['x'], b['y']
            choices = [(abs(x-px)+abs(y-py), i, px, py, pvx, pvy)
                       for i, (px, py, pvx, pvy) in enumerate(self.barrels) if i not in used]
            match = min(choices) if choices else None
            if match and match[0] <= 9:
                _, i, px, py, pvx, pvy = match
                used.add(i)
                dx, dy = x-px, y-py
                if dy >= 2:
                    vx, vy = 0, 4
                elif dx:
                    vx, vy = (2 if dx > 0 else -2), 0
                else:
                    vx, vy = pvx, pvy
            else:
                row = min(range(6), key=lambda r: abs(y-self.barrel_y(x,r)))
                vx, vy = (2 if row % 2 else -2), 0
                if abs(y-self.barrel_y(x,row)) > 2:
                    vx, vy = 0, 4
            motions.append((x, y, vx, vy))
        self.barrels = motions
        self.bmotions = motions

    def barrel_safe_climb(self, x, source, goal):
        horizon = int((source-goal)*.75) + 4
        for motion in self.bmotions:
            bx, by, vx, vy = motion
            if by > source + 15 or by < goal - 35:
                continue
            for t, states in self.barrel_paths(motion, horizon, x-12, x+12):
                py = max(goal, source-max(0,t-1)*4/3)
                if any(abs(xx-x) <= 11 and abs(yy-py) <= 12 for xx,yy,rr,ff in states):
                    return False
        return True

    def barrel_paths(self, motion, horizon, low, high):
        bx, by, vx, vy = motion
        # Include possible ladder drops as well as continued rolling.
        drops = {5:(74,106), 4:(46,66,98), 3:(62,86,106), 2:(46,78), 1:(70,106)}
        if vy:
            row = max((r for r in range(6) if self.barrel_y(bx,r) >= by-1), default=0)
            states = [(float(bx), float(by), row, True)]
        else:
            row = min(range(6), key=lambda r: abs(by-self.barrel_y(bx,r)))
            states = [(float(bx), float(by), row, False)]
        for t in range(1, horizon+1):
            new = []
            for xx, yy, rr, falling in states:
                if falling:
                    yy += 4
                    if yy >= self.barrel_y(xx,rr):
                        yy = self.barrel_y(xx,rr)
                        falling = False
                    new.append((xx,yy,rr,falling))
                else:
                    direction = 1 if rr % 2 else -1
                    xx += 2*direction
                    if xx <= 32 or xx >= 120:
                        xx = max(32,min(120,xx))
                        if rr > 0:
                            new.append((xx,yy,rr-1,True))
                        else:
                            new.append((xx,yy,rr,False))
                    else:
                        yy = self.barrel_y(xx,rr)
                        new.append((xx,yy,rr,False))
                        if rr > 0:
                            for ladder in drops.get(rr, ()):
                                if abs(xx-ladder) < 2 and low <= ladder <= high:
                                    new.append((float(ladder),yy,rr-1,True))
            states = list(set(new))
            yield t, states

    def rivet_action(self, objects, x, y):
        ground = 155 - 28 * self.rlevel
        if y > ground:
            if self.rclimb is None:
                ladder_y = ground + 16
                ladders = [o['x'] for o in objects if o['category'] == 'Ladder'
                           and o['y'] == ladder_y and o['height'] >= 30]
                self.rclimb = min(ladders or [40], key=lambda z: abs(z-x))
            target = self.rclimb
            if x < target - 1:
                action = 3
            elif x > target:
                action = 4
            else:
                if self.rclimbing:
                    return 2
                previous_ground = ground + 28
                if y < previous_ground - 1:
                    near = any(b['category'] == 'Fireball' and b['y'] == previous_ground + 9
                               and abs(b['x'] - x) < 25 for b in objects)
                    return 1 if near else 0
                if not self.safe_climb(objects, x, previous_ground, ground):
                    return 1
                self.rclimbing = True
                return 2
            direction = 1 if action == 3 else -1
            previous_ground = ground + 28
            if not self.rclimbing:
                for hole in (52, 104):
                    removed = not any(o['category'] == 'Rivet' and o['x'] == hole and o['y'] == previous_ground + 17 for o in objects)
                    if removed and 0 <= (hole-x) * direction <= 6:
                        return action + 8
                for b in objects:
                    if b['category'] == 'Fireball' and abs(b['x']-x) < 25 and b['y'] == previous_ground + 9:
                        return action + 8
            return action
        self.rclimb = None
        self.rclimbing = False
        rivets = [o for o in objects if o['category'] == 'Rivet' and o['y'] == ground + 17]
        if self.rtarget is not None and (self.rtarget + 8*self.rdirection - x)*self.rdirection > 0:
            return 11 if self.rdirection > 0 else 12
        self.rtarget = None
        if not rivets:
            self.rlevel = min(4, self.rlevel + 1)
            self.rtarget = None
            return 2
        self.rtarget = min(rivets, key=lambda o: abs(o['x']-x))['x']
        self.rdirection = 1 if x < self.rtarget else -1
        return 11 if self.rdirection > 0 else 12

    def safe_climb(self, objects, x, source, goal):
        for b in objects:
            if b['category'] != 'Fireball':
                continue
            if not goal - 14 <= b['y'] <= source + 14:
                continue
            vx = self.velocities.get(b['y'], 2)
            for t in range(1, 25):
                px = b['x'] + vx*t
                # Fireballs turn at the edges of the screen's platforms.
                while px < 32 or px > 120:
                    px = 64-px if px < 32 else 240-px
                py = max(goal, source - max(0, t-1)*4/3)
                if abs(b['y']-py) <= 12 and abs(px-x) <= 11:
                    return False
        return True
