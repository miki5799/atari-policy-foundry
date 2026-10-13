"""Predict moving ice and hazards from public objects; steer each jump online."""

import math


class Policy:
    Y = (56, 84, 109, 134, 159)
    ICE_Y = (0, 98, 122, 147, 172)

    def __init__(self):
        self.reset()

    def reset(self):
        self.row = 0
        self.target = None
        self.age = 0
        self.direction = 1
        self.previous_ice = None
        self.previous_enemies = None
        self.lives = 3
        self.progress = 0
        self.speeds = [0, -.5, .5, -.5, .5]
        self.speed_samples = [[] for _ in range(5)]
        self.enemy_speeds = [0, .75, .75, .75, -.75]
        self.enemy_samples = [[] for _ in range(5)]
        self.goal_x = 68
        self.note = {}
        self.no_player = False
        self.fire_step = -100
        self.air_speed = 2.0
        self.score = 0
        self.entering = False
        self.level = 1

    @staticmethod
    def wrap_delta(d):
        # Floes wrap across the 152-pixel playfield, including clipped pieces.
        return (d+76) % 152-76

    def parse(self, objects):
        ice = [[] for _ in range(5)]
        enemies = [[] for _ in range(5)]
        for o in objects:
            c = o['category']
            if c in ('IceWhite', 'IceBlue'):
                r = min(range(1, 5), key=lambda r: abs(o['y']-self.ICE_Y[r]))
                ice[r].append(o)
            elif c in ('SnowGoose', 'Crab', 'Clam', 'Fish'):
                r = min(range(1, 5), key=lambda r: abs(o['y']-(self.Y[r]-2)))
                enemies[r].append(o)
            elif c == 'Bear':
                enemies[0].append(o)
        if self.previous_ice:
            for r in range(1, 5):
                ds = []
                for o in ice[r]:
                    if o['x'] > 8 and o['x']+o['width'] < 160:
                        old = self.previous_ice[r]
                        if old:
                            q = min(old, key=lambda q: abs(self.wrap_delta(o['x']-q['x'])))
                            d = self.wrap_delta(o['x']-q['x'])
                            if abs(d) <= 6 and q['width'] == o['width']:
                                ds.append(d)
                if ds:
                    self.speed_samples[r].append(sorted(ds)[len(ds)//2])
                    self.speed_samples[r] = self.speed_samples[r][-16:]
                    self.speeds[r] = sum(self.speed_samples[r])/len(self.speed_samples[r])
                ed = []
                for o in enemies[r]:
                    old = [q for q in self.previous_enemies[r] if q['category']==o['category']]
                    if old:
                        q = min(old, key=lambda q: abs(o['x']-q['x']))
                        d = o['x']-q['x']
                        if abs(d) <= 32:
                            ed.append(d)
                if ed:
                    self.enemy_samples[r].append(sorted(ed)[len(ed)//2])
                    self.enemy_samples[r] = self.enemy_samples[r][-8:]
                    self.enemy_speeds[r] = sum(self.enemy_samples[r])/len(self.enemy_samples[r])
            if enemies[0] and self.previous_enemies[0]:
                d = enemies[0][0]['x']-self.previous_enemies[0][0]['x']
                if abs(d) <= 32:
                    self.enemy_samples[0].append(d)
                    self.enemy_samples[0] = self.enemy_samples[0][-8:]
                    signs = [v for v in self.enemy_samples[0] if v]
                    if signs:
                        self.enemy_speeds[0] = math.copysign(max(abs(v) for v in signs),signs[-1])
        self.previous_ice = ice
        self.previous_enemies = enemies
        return ice, enemies

    def intervals(self, r, horizon, ice, margin=3):
        width = max((o['width'] for o in ice[r]), default=24)
        out = []
        for o in ice[r]:
            left = o['x']
            if left == 8 and o['width'] < width:
                left = 8+o['width']-width
            left += self.speeds[r]*horizon
            for shift in (-152, 0, 152):
                lo = max(11, left+shift+margin)
                hi = min(156, left+shift+width-margin)
                if lo <= hi:
                    out.append((lo, hi))
        return out

    def risk(self, x, r, horizon, enemies):
        danger = 0
        for o in enemies[r]:
            if o['category'] == 'Fish':
                continue
            v = self.enemy_speeds[r]
            if r == 0:
                positions = []
                for t in (-1,0,1,2,3):
                    z = (o['x']-26+v*max(0,horizon+t)) % 232
                    positions.append(26+(z if z<=116 else 232-z)+10)
                distance = min(abs(x-ex) for ex in positions)
            else:
                ex = o['x']+o['width']/2+v*horizon
                distance = min(abs(x-(ex+v*t)) for t in (-1, 0, 1))
            radius = 13 if r else 23
            danger += max(0, radius+abs(v)-distance)**2
        return danger

    def landing(self, x, source, destination, horizon, ice, enemies, full=False):
        carry = self.speeds[min(source, destination)]
        natural = x+carry*horizon
        reach = max(0, self.air_speed*horizon-.6)
        if destination == 0:
            q = max(natural-reach, min(126, natural+reach))
            danger = self.risk(q,0,horizon,enemies)
            if enemies[0] and source == 1 and horizon >= 7:
                # Allow time to land and climb into the door before the bear
                # returns from the left edge. Entry interrupted by a bear can
                # leave the game stuck, so use a conservative takeoff window.
                bear_x = enemies[0][0]['x']
                if not (75 <= bear_x <= 110 and self.enemy_speeds[0] < -.25):
                    danger = max(danger,1000)
            return q, danger
        best = None
        for lo, hi in self.intervals(destination, horizon, ice):
            lo = max(lo, natural-reach)
            hi = min(hi, natural+reach)
            if lo > hi:
                continue
            candidates = [lo, hi, (lo+hi)/2, max(lo, min(hi, natural))]
            candidates += list(range(math.ceil(lo), math.floor(hi)+1, 2))
            for q in candidates:
                danger = self.risk(q, destination, horizon, enemies)
                edge = min(q-lo, hi-q)
                cost = abs(q-natural)*.25+danger*20-max(0, min(3, edge))*.4
                if full:
                    cost += abs(126-q)*.9
                if destination in (1, 4):
                    following = 2 if destination == 1 else 3
                else:
                    following = destination+self.direction
                if full:
                    following = destination-1 if destination>1 else 2
                intervals = self.intervals(following, horizon+8, ice)
                if intervals:
                    distance = min(max(lo2-q, 0, q-hi2) for lo2, hi2 in intervals)
                    cost += max(0, distance-self.air_speed*7)*2
                if best is None or cost < best[0]:
                    best = (cost, q, danger)
        if best is None:
            return None, 100000
        return best[1], best[2]

    def horizontal(self, x, goal, carry=0):
        error = goal-x-carry
        threshold = max(1.0,self.air_speed*.5)
        if error > threshold:
            return 3
        if error < -threshold:
            return 4
        return 0

    def act(self, observation):
        objects = observation['objects']
        hud = {o['category']: o['value'] for o in objects if o['hud']}
        lives = hud.get('Lives', self.lives)
        progress = hud.get('IglooProgress', self.progress)
        score = hud.get('PlayerScore',self.score)
        if progress > self.progress:
            delta = (score-self.score) % 200
            if 10 <= delta <= 90 and delta % 10 == 0:
                self.air_speed = max(self.air_speed,1.5 + delta/20)
        self.score = score
        player = next((o for o in objects if o['category'] == 'Player'), None)
        if player is None:
            self.no_player = True
            return 0
        if self.no_player and progress == 0 and self.entering:
            self.level += 1
            # Steering continues to speed up after the ice-point award caps.
            self.air_speed = min(9.0, 1.5+.5*self.level)
        if lives < self.lives or (self.no_player and progress == 0):
            self.row = 0
            self.target = None
            self.direction = 1
            self.previous_ice = None
            self.previous_enemies = None
            self.speed_samples = [[] for _ in range(5)]
            self.enemy_samples = [[] for _ in range(5)]
            self.entering = False
        self.no_player = False
        self.lives, self.progress = lives, progress
        ice, enemies = self.parse(objects)
        x, y = player['x']+4, player['y']
        full = progress >= 16
        if self.entering:
            return 2
        if self.target is not None:
            self.age += 1
            if self.age <= 2 and y == self.Y[self.row]:
                self.age = 0
                return 5 if self.target > self.row else 2
            if self.age >= 7 and y == self.Y[self.target]:
                self.row = self.target
                self.target = None
            elif self.age > 12:
                if y in self.Y:
                    self.row = self.Y.index(y)
                    self.target = None
                else:
                    return 2 if y < 56 and full else 0
        if self.target is not None:
            remaining = max(0, 8-self.age)
            q, risk = self.landing(x, self.row, self.target, remaining, ice, enemies, full)
            if q is not None:
                self.goal_x = q
            carry = self.speeds[min(self.row, self.target)]
            self.note = {'row':self.row,'target':self.target,'age':self.age,'goal':self.goal_x,'risk':risk}
            return self.horizontal(x, self.goal_x-carry*max(0,remaining-1), carry)
        if y == 56:
            self.row = 0
        if self.row == 0 and full:
            self.note = {'mode':'igloo','x':x}
            if 125 <= x <= 131:
                self.entering = True
                return 2
            if x > 131:
                return 4
            bear = next((o for o in objects if o['category']=='Bear'), None)
            if bear and x < 111:
                destination = 1
            else:
                return 3
        elif full:
            if self.row == 1 and x < 111:
                hazard = max(self.risk(x+self.speeds[1]*t,1,t,enemies) for t in (1,3,5,8))
                if self.speeds[1] < -.1 and observation['episode_step']-self.fire_step > 8 and hazard < 1:
                    self.fire_step = observation['episode_step']
                    self.speeds[1] = -self.speeds[1]
                    self.speed_samples[1] = []
                    self.previous_ice[1] = []
                    self.note={'mode':'reverse','row':1,'x':x}
                    return 1
                if self.speeds[1] >= 0 and hazard < 1:
                    nx = x+2+self.speeds[1]
                    safe = any(lo<=nx<=hi for lo,hi in self.intervals(1,1,ice,3))
                    self.note={'mode':'ride','row':1,'x':x}
                    return 3 if safe else 0
                destination = 2
            else:
                destination = self.row-1
        else:
            if self.row == 4:
                self.direction = -1
            if self.row <= 1:
                self.direction = 1
            destination = self.row+self.direction
        q, risk = self.landing(x, self.row, destination, 8, ice, enemies, full)
        if q is None or risk > 1:
            alternatives = []
            for r in (self.row-1, self.row+1):
                if r < 1 or r > 4 or r == destination:
                    continue
                aq, ar = self.landing(x, self.row, r, 8, ice, enemies, full)
                if aq is not None and ar < 1:
                    alternatives.append((r,aq,ar))
            if alternatives and (q is None or risk > 4):
                destination,q,risk = alternatives[0]
            else:
                moves = []
                for action, dx in ((0,0),(3,2),(4,-2)):
                    nx = x+dx+self.speeds[self.row]
                    support = self.row == 0 or any(lo<=nx<=hi for lo,hi in self.intervals(self.row,1,ice,1))
                    if not support:
                        continue
                    tq,tr = self.landing(nx,self.row,destination,8,ice,enemies,full)
                    d = min((max(lo-nx,0,nx-hi) for lo,hi in self.intervals(destination,9,ice)),default=100)
                    score = (tr if tq is not None else 1000+d)*20+self.risk(nx,self.row,1,enemies)*50
                    if full:
                        score += abs(nx-126)*.1
                    moves.append((score,action))
                if moves:
                    self.note={'row':self.row,'mode':'wait','destination':destination,'risk':risk}
                    return min(moves)[1]
        if q is None:
            return 0
        self.target = destination
        self.age = 0
        self.goal_x = q
        carry = self.speeds[min(self.row,self.target)]
        horizontal = self.horizontal(x,q-carry*7,carry)
        vertical = 5 if destination>self.row else 2
        self.note={'row':self.row,'target':self.target,'age':0,'goal':q,'risk':risk}
        if horizontal == 3:
            return 8 if vertical==5 else 6
        if horizontal == 4:
            return 9 if vertical==5 else 7
        return vertical

    def explain(self):
        return self.note
