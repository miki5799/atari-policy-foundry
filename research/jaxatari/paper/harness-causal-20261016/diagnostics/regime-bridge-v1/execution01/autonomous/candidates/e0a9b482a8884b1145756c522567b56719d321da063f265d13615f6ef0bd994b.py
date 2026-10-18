class Policy:
    GROUNDS = (212, 188, 164, 140, 116, 92, 68, 44, 24)
    TARGETS = (140, 76, 140, 76, 140, 76, 132, 76)

    def __init__(self):
        self.reset()

    def reset(self):
        self.bombs = []
        self.pose = 0
        self.jump_floor = None
        self.jump_age = 0
        self.jump_boost = False
        self.jump_descending = False
        self.previous_y = None
        self.reason = ''
        self.floor = 0
        self.speed = 2

    def act(self, observation):
        objects = observation['objects']
        bombs = []
        old = list(self.bombs)
        for b in objects:
            if b['category'] not in ('Bomb', 'MagicBomb'):
                continue
            match = min(old, key=lambda q: abs(q[0]-b['x'])+abs(q[1]-b['y']), default=None)
            vx, vy, heading = 0, 0, 2
            if match and abs(match[0]-b['x'])+abs(match[1]-b['y']) <= 8:
                old.remove(match)
                vx, vy = b['x']-match[0], b['y']-match[1]
                if abs(vx) == 4:
                    self.speed = 4
                if abs(vx) in (1, 3, 5):
                    vx = self.speed if vx > 0 else -self.speed
                heading = vx if vx else match[4]
                if abs(vx) > 5:
                    vx = 4 if vx > 0 else -4
            bombs.append((b['x'], b['y'], vx, vy, heading))
        self.bombs = bombs
        player = next((o for o in objects if o['category'] == 'Player'), None)
        if player is None:
            self.jump_floor = None
            self.pose = 0
            self.previous_y = None
            return 0
        x, y = player['x'], player['y']
        previous_y = self.previous_y
        self.previous_y = y
        if self.jump_floor is not None:
            self.jump_age += 1
            if y < self.jump_floor-12:
                self.jump_boost = True
            if previous_y is not None and y > previous_y:
                self.jump_descending = True
            target_y = self.jump_floor-24 if self.jump_boost else self.jump_floor
            landed = y >= target_y and (not self.jump_boost or self.jump_descending)
            if self.jump_age <= 2 or (not landed and self.jump_age < 50):
                self.reason = 'jump'
                return 0
            self.jump_floor = None
        if y not in self.GROUNDS:
            self.pose = 1
            self.reason = 'climb'
            return 2
        floor = self.GROUNDS.index(y)
        self.floor = floor
        if floor >= 8:
            self.pose = 0
            return 3 if x < 96 else 0
        u = x + self.pose
        ladder = self.TARGETS[floor]
        runs = sorted((p['x'], p['x']+p['width']) for p in objects if p['category'] == 'Platform' and p['y'] == y+15)
        holes = [(a[1], b[0]) for a, b in zip(runs, runs[1:]) if b[0] > a[1]]
        upper_runs = sorted((p['x'], p['x']+p['width']) for p in objects if p['category'] == 'Platform' and p['y'] == y-9)
        upper_holes = [(a[1], b[0]) for a, b in zip(upper_runs, upper_runs[1:]) if b[0] > a[1]]
        magic_near = any(b['category'] == 'MagicBomb' and abs(b['y']-y-2) < 12 and abs(b['x']-u) < 45 for b in objects)
        bonus = next((b['value'] for b in objects if b['category'] == 'BonusPoints'), 990)
        farming = (floor == 5 and bonus > 250) or (floor == 6 and bonus > 200)
        if farming:
            ladder = 88 if floor == 5 else 64
        forecast = self.forecast(bombs, 110 if floor == 6 else 25)
        can_climb = not farming
        if floor == 6 and not farming and 132 <= u <= 135 and bonus > 80:
            player_path = []
            for t in range(111):
                if t <= 24:
                    player_path.append(68-t)
                elif t <= 24+u-79:
                    player_path.append(44)
                else:
                    player_path.append(44-(t-24-(u-79)))
            following = self.forecast(bombs, 110, player_path)
            for t in range(1, 100):
                if t <= 24:
                    tx, ty = u, 68-t
                elif t <= 24+u-79:
                    tx, ty = u-(t-24), 44
                else:
                    tx, ty = 79, 44-(t-24-(u-79))
                if ty < 24:
                    break
                if any(abs(tx-bx) < 8 and -18 <= by-ty <= 9 for bx,by in forecast[t]+following[t]):
                    can_climb = False
                    break
        action = self.plan(u, y, ladder, holes, forecast, floor < 7, self.pose != 1, can_climb, upper_holes if magic_near else ())
        if action == 1:
            self.jump_floor = y
            self.jump_age = 0
            self.jump_boost = False
            self.jump_descending = False
            self.pose = 0
        elif action == 4:
            self.pose = 3
        elif action == 3:
            self.pose = 0
        elif action == 2:
            self.pose = 1
        self.reason = ('wait', 'fire', 'up', 'right', 'left')[action]
        return action

    @staticmethod
    def forecast(bombs, horizon, player_path=None):
        result = [[] for _ in range(horizon+1)]
        for bx, by, vx, vy, heading in bombs:
            if (by-46) % 24 == 0 and vx:
                vy = 0
            if not vx and not vy:
                vx = heading
            low, high = (20, 136) if by < 60 else (12, 144)
            landing = 46 + 24 * (int((by-46)//24)+1) if vy > 0 else 46 + 24 * int((by-46)//24)
            if vy < 0 and by == landing:
                landing -= 24
            for t in range(1, horizon+1):
                if vy:
                    by += vy
                    if (vy > 0 and by >= landing) or (vy < 0 and by <= landing):
                        by = landing
                        vy = 0
                        vx = heading
                        if bx > 130:
                            vx = -abs(heading)
                        elif bx < 25:
                            vx = abs(heading)
                        low, high = (20, 136) if by < 60 else (12, 144)
                else:
                    if player_path is not None:
                        level = round((214-by)/24)
                        up = {0:(12,140),1:(76,),2:(12,140),3:(76,),4:(12,140),5:(76,),6:(20,132)}.get(level, ())
                        down = {1:(12,140),2:(76,),3:(12,140),4:(76,),5:(12,140),6:(76,),7:(20,132)}.get(level, ())
                        destinations = up if player_path[t] < by-10 else down if player_path[t] > by+10 else ()
                        crossed = next((z for z in destinations if min(bx,bx+vx) <= z <= max(bx,bx+vx)), None)
                        if crossed is not None:
                            bx = crossed
                            vy = -2 if player_path[t] < by-10 else 4
                            landing = by-24 if vy < 0 else by+24
                            by += vy
                            result[t].append((bx,by))
                            continue
                    bx += vx
                    if bx > high:
                        bx = high-(bx-high)
                        vx = -abs(vx)
                    elif bx < low:
                        bx = low+(low-bx)
                        vx = abs(vx)
                result[t].append((bx, by))
        return result

    @staticmethod
    def plan(u, y, ladder, holes, forecast, can_jump, ready_jump=True, can_climb=True, upper_holes=()):
        def distance(x, climb):
            return max(ladder-x, x-(ladder+3), 0) + 24-climb

        beam = {(u, -1, 0): (0.0, 0)}
        left_bound, right_bound = (20,137) if y == 44 else (9,145)
        for t in range(1, 25):
            candidates = {}
            danger = forecast[t]
            for (px, phase, climb), (cost, first) in beam.items():
                if climb == 24:
                    options = ((px, -1, 24, 0),)
                elif climb:
                    options = ((px, -1, climb+1, 2),)
                elif phase >= 0:
                    options = ((min(right_bound, px+1), phase+1 if phase < 12 else -1, 0, 0),)
                else:
                    options = [(max(left_bound, px-1), -1, 0, 4), (min(right_bound, px+1), -1, 0, 3)]
                    if t != 1 or ready_jump:
                        options.append((px, -1, 0, 0))
                    if can_jump and (t != 1 or ready_jump):
                        options.append((px, 0, 0, 1))
                    if can_climb and ladder <= px <= ladder+3:
                        options.append((px, -1, 1, 2))
                for nx, np, nc, action in options:
                    score = cost + 0.025*distance(nx, nc) + (0.15 if action == 1 else 0)
                    if action == 1 and any(a-2 <= nx+14 <= b+2 for a,b in upper_holes):
                        score += 10000
                    if nc < 24:
                        py = y-nc
                        if np < 0:
                            if not nc and any(a <= nx+2 < b for a, b in holes):
                                score += 10000
                            for bx, by in danger:
                                if -18 <= by-py <= 9:
                                    dx = abs(nx-bx)
                                    if dx < 6:
                                        score += 1000*(6-dx)
                                    elif dx < 10:
                                        score += 0.1*(10-dx)
                    state = (nx, np, nc)
                    choice = (score, action if t == 1 else first)
                    if state not in candidates or score < candidates[state][0]:
                        candidates[state] = choice
            if len(candidates) > 90:
                beam = dict(sorted(candidates.items(), key=lambda kv: kv[1][0]+0.65*distance(kv[0][0], kv[0][2]))[:90])
            else:
                beam = candidates
        state, value = min(beam.items(), key=lambda kv: kv[1][0]+distance(kv[0][0], kv[0][2]))
        return value[1]

    def explain(self):
        return {'reason': self.reason, 'floor': self.floor}
