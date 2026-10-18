class Policy:
    """Climb visible ladders, with running jumps over gaps and bombs."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.tick = 0
        self.previous = None
        self.last_action = 0
        self.facing = 1
        self.bombs = []
        self.climb = None
        self.climb_wait = 0
        self.climb_started = False
        self.align_scan = 0
        self.jump = None
        self.jump_tick = -100
        self.last_floor = None
        self.prepare_jump = False
        self.evade_until = 0
        self.evade_direction = 1

    def act(self, observation):
        self.tick += 1
        groups = {}
        for o in observation.get('objects', []):
            groups.setdefault(o['category'], []).append(o)
        ps = groups.get('Player', [])
        if not ps:
            self.previous = None
            self.climb = None
            self.jump = None
            self.facing = 1
            self.prepare_jump = False
            self.last_floor = None
            return self.emit(2)
        p = ps[0]
        raw_x = p['x']
        feet = p['y'] + p['height']
        dx = dy = 0
        if self.previous is not None:
            dx = raw_x - self.previous[0]
            dy = feet - self.previous[1]
            if self.last_action in (0,1,3):
                self.facing = 1
            elif self.last_action == 4 and self.jump is None:
                self.facing = -1
        # Renderer anchors differ between left/right walking and climbing.
        if self.jump is not None:
            anchor = 1
        elif self.last_action == 2:
            anchor = 2
        else:
            anchor = 4 if self.facing < 0 else 1
        x = raw_x+anchor
        self.previous = (raw_x, feet)
        platforms = groups.get('Platform', [])
        ladders = groups.get('Ladder', [])
        floors = sorted(set(q['y'] for q in platforms))
        floor = min(floors, key=lambda y: abs(feet-y-1)) if floors else feet-1
        grounded = abs(feet-floor-1) <= 1

        tracked = []
        for b in groups.get('Bomb', []) + groups.get('MagicBomb', []):
            bx = b['x'] + b['width']/2
            by = b['y'] + b['height']/2
            matches = [z for z in self.bombs if z[4] == b['category'] and
                       abs(z[0]-bx) < 10 and abs(z[1]-by) < 10]
            if matches:
                old = min(matches, key=lambda z: abs(z[0]-bx)+abs(z[1]-by))
                bvx, bvy = bx-old[0], by-old[1]
            else:
                bvx, bvy = 0, 0
            tracked.append((bx, by, bvx, bvy, b['category']))
        self.bombs = tracked

        if p['height'] < 16 or feet > max(floors, default=227)+5:
            self.climb = None
            self.jump = None
            self.prepare_jump = False
            return self.emit(2)

        if self.prepare_jump:
            self.prepare_jump = False
            self.jump = (floor+1,0)
            self.jump_tick = self.tick
            return self.emit(1)

        if self.jump is not None:
            base, direction = self.jump
            age = self.tick-self.jump_tick
            if age > 2 and grounded and abs(dy) < .1:
                self.jump = None
            elif age > 50:
                self.jump = None
            else:
                return self.emit(3 if direction>0 else 0)

        if self.climb is not None:
            lx, goal, bottom = self.climb
            if feet <= goal:
                self.climb = None
                self.climb_started = False
                self.climb_wait = 0
                self.align_scan = 0
                grounded = True
                floor = goal-1
            elif self.climb_started:
                if dy < 0:
                    self.climb_wait = 0
                else:
                    self.climb_wait += 1
                if self.climb_wait < 12:
                    return self.emit(2)
                self.climb = None
                self.climb_started = False
            else:
                if dy < 0:
                    self.climb_started = True
                    self.climb_wait = 0
                    return self.emit(2)
                self.climb_wait += 1
                if self.climb_wait > 7:
                    self.align_scan += 1
                    self.climb_wait = 0
                offsets = (0,-1,1,-2,2,-3,3,-4,4,-5,5,-6,6)
                target = lx+offsets[self.align_scan % len(offsets)]
                if abs(target-x) > .55:
                    return self.emit(3 if target>x else 4)
                return self.emit(2)

        if not grounded and self.last_floor is not None and abs(dy) > .1:
            floor = self.last_floor
        else:
            self.last_floor = floor

        choices = []
        for l in ladders:
            bottom = l['y']+l['height']
            if abs(bottom-floor) <= 5 and l['y'] < floor-8:
                lx = l['x']+l['width']/2
                top = max((y for y in floors if y<l['y']), default=l['y']-4)
                cost = abs(lx-x)
                # A running FIRE jump moves right. Choose routes whose holes
                # can be crossed in that direction.
                if lx < x:
                    runs = sorted((q['x'],q['x']+q['width']) for q in platforms
                                  if q['y']==floor)
                    if any(lx < a[1] < b[0] < x for a,b in zip(runs,runs[1:])):
                        cost += 1000
                for bx, by, vx, vy, category in tracked:
                    if abs(by-(floor-6)) < 8 and min(x,lx)-8 < bx < max(x,lx)+8:
                        cost += 8
                choices.append((cost,lx,top+1,bottom))
        if choices:
            _, target, goal, bottom = min(choices)
        else:
            princess = groups.get('Princess', [])
            target = princess[0]['x']+princess[0]['width']/2 if princess else 80
            goal, bottom = None, None
        climb_clear = True
        if goal is not None and abs(target-x) <= 16:
            climb_clear = self.safe_climb(target, floor, goal, abs(target-x), tracked)
            if not climb_clear:
                side = 1 if x>target else -1
                wait_x = max(20,min(140,target+side*12))
                if abs(wait_x-target)<6:
                    wait_x = target+12 if target<80 else target-12
                target = wait_x
        direction = 1 if target>x else -1 if target<x else 0
        action = 3 if direction>0 else 4 if direction<0 else 0

        if grounded and self.tick < self.evade_until:
            return self.emit(3 if self.evade_direction>0 else 4)
        vertical_danger = False
        running_danger = False
        urgent = False
        for bx, by, vx, vy, category in tracked:
            dist = bx-x
            if vy>0 and abs(dist)<9 and -33 < by-feet < -10 and grounded:
                self.evade_direction = -1 if bx>=x else 1
                if x>136:
                    self.evade_direction = -1
                elif x<24:
                    self.evade_direction = 1
                self.evade_until = self.tick+5
                return self.emit(3 if self.evade_direction>0 else 4)
            if abs(by-(feet-7)) < 8 and abs(vy)<2:
                closing = dist*(vx-direction) < 0
                if not closing and abs(dist)>7:
                    continue
                head_on_right = direction>0 and vx < -1 and dist>0
                if head_on_right and abs(dist)<=21:
                    running_danger = True
                elif abs(dist)<= (14 if self.last_action==0 else 16):
                    vertical_danger = True
                if abs(dist)<=6:
                    urgent = True

        gap = False
        if grounded and direction:
            runs = sorted((q['x'],q['x']+q['width']) for q in platforms if q['y']==floor)
            for a,b in zip(runs,runs[1:]):
                lo,hi = a[1],b[0]
                distance = lo-x if direction>0 else x-hi
                if 0 <= distance <= 8 and (target>hi if direction>0 else target<lo):
                    gap = True
        can_jump = grounded and self.tick-self.jump_tick>9 and floor != min(floors, default=39)
        if can_jump:
            right_running = direction>0 and self.last_action==3 and dx>0
            if running_danger and right_running:
                landing = x+13
                runs = sorted((q['x'],q['x']+q['width']) for q in platforms if q['y']==floor)
                if any(a[1]-1 <= landing <= b[0]+1 for a,b in zip(runs,runs[1:])):
                    running_danger = False
                    vertical_danger = True
            if (gap and direction>0 or running_danger) and right_running:
                self.jump = (floor+1,1)
                self.jump_tick = self.tick
                return self.emit(1)
            if vertical_danger or urgent:
                if self.last_action==0 or urgent:
                    moving = 1 if self.last_action in (3,4) else 0
                    self.jump = (floor+1,moving)
                    self.jump_tick = self.tick
                    return self.emit(1)
                self.prepare_jump = True
                return self.emit(0)
        if goal is not None and climb_clear and abs(target-x) <= .55:
            self.climb = (target,goal,bottom)
            self.climb_wait = 0
            self.climb_started = False
            self.align_scan = 0
            return self.emit(2)
        return self.emit(action)

    def safe_climb(self, x, floor, goal, approach, bombs):
        horizon = int(approach)+30
        for bx,by,vx,vy,category in bombs:
            if abs(by-(goal-7)) < 8:
                # At ladder mouths a bomb can fall, so reserve the complete
                # approach/ascent interval, including the early part.
                for t in range(horizon+1):
                    px = bx+vx*t
                    while px<12 or px>148:
                        px = 24-px if px<12 else 296-px
                    if abs(px-x)<10:
                        return False
            elif vy>0 and abs(bx-x)<10 and goal-30 < by < floor+4:
                return False
            elif abs(by-(floor-6))<8:
                for t in range(int(approach)+13):
                    if abs(bx+vx*t-x)<8:
                        return False
        return True

    def emit(self,action):
        self.last_action = int(action)
        return int(action)
