"""Plan adjacent jumps from the public moving-ice observations."""


class Policy:
    GROUND = (56, 84, 109, 134, 159)
    ICE_Y = (98, 122, 147, 172)

    def __init__(self):
        self.reset()

    def reset(self):
        self.previous = None
        self.speeds = [-0.5, 0.5, -0.5, 0.5]
        self.hazards = []
        self.jump = None
        self.heading = 1
        self.lives = None
        self.level = 1
        self.progress = 0
        self.note = None
        self.motion_history = []
        self.horizontal_speed = 2.0
        self.last_fire = -100
        self.step = 0
        self.absent = False
        self.stall = 0
        self.last_player = None

    def read(self, observation):
        ice = [[] for _ in range(4)]
        hazards = []
        player = None
        hud = {}
        for obj in observation['objects']:
            cat = obj['category']
            if cat == 'Player':
                player = obj
            elif cat in ('IceWhite', 'IceBlue'):
                row = min(range(4), key=lambda i: abs(self.ICE_Y[i]-obj['y']))
                ice[row].append(obj)
            elif obj['hud']:
                hud[cat] = obj['value']
            elif cat in ('SnowGoose', 'Crab', 'Clam', 'Bear', 'Fish'):
                hazards.append(obj)
        return player, ice, hazards, hud

    def update_motion(self, ice, hazards):
        self.motion_history.append((ice,hazards))
        if len(self.motion_history)>9:
            self.motion_history.pop(0)
        if len(self.motion_history)>1:
            old_ice, old_hazards = self.motion_history[-2]
            dt = 1
            for r in range(4):
                shifts = []
                for block in ice[r]:
                    if block['width'] < 8 or block['x']==8:
                        continue
                    matches = [b for b in old_ice[r] if b['width'] == block['width']]
                    if matches:
                        d = min((block['x']-b['x'] for b in matches), key=abs)
                        if abs(d) <= dt*3:
                            shifts.append(d/dt)
                if shifts:
                    d = sum(shifts)/len(shifts)
                    self.speeds[r] = self.speeds[r]*0.85+d*0.15
                for block in ice[r]:
                    matches = [b for b in old_ice[r] if b['width']==block['width'] and b['x']!=8]
                    if matches:
                        previous = min(matches,key=lambda b: abs(block['x']-b['x']))
                        d = block['x']-previous['x']
                        if abs(d)<=3:
                            block['velocity'] = previous.get('velocity',d)*0.65+d*0.35
            for h in hazards:
                matches = [p for p in old_hazards if p['category']==h['category'] and p['y']==h['y']]
                if matches:
                    d = min((h['x']-p['x'] for p in matches), key=abs)
                    previous = min(matches,key=lambda p: abs(h['x']-p['x']))
                    if h['category']=='Bear' and abs(d)<16:
                        magnitude = abs(previous.get('velocity',d))*0.5+abs(d)*0.5
                        h['velocity'] = magnitude*(1 if d>0 else -1 if d<0 else 0)
                    else:
                        h['velocity'] = previous.get('velocity',d)*0.75+d*0.25 if abs(d)<dt*8 else 0
                else:
                    h['velocity'] = -0.8 if h['x']>80 else 0.8
        else:
            for h in hazards:
                h['velocity'] = -0.8 if h['x']>80 else 0.8
        self.previous = (ice, hazards)

    def segments(self,r,t,ice):
        blocks = ice[r]
        width = max((b['width'] for b in blocks),default=24)
        starts = {}
        for b in blocks:
            start = b['x']
            if start==8 and b['width']<width:
                start += b['width']-width
            starts[(start-8)%152+8] = b.get('velocity',self.speeds[r])
        for start in sorted(starts):
            velocity = starts[start] if t<=1 else self.speeds[r]
            left = (start-8+velocity*t)%152+8
            for lo,hi in ((left,min(160,left+width)),(8,left+width-152)):
                if hi-lo>=8:
                    yield max(9,lo),min(149,hi-6)

    def landing(self, row, x, remaining, ice, hazards, future=True):
        if row == 0:
            if self.progress>=16:
                return 122,abs(x-122)*0.2
            return max(12, min(144, x)), 0
        r = row-1
        best = None
        for lo,hi in self.segments(r,remaining,ice):
            if lo>hi:
                continue
            center = (lo+hi)/2
            for target in (center, max(lo,min(hi,x)), lo, hi):
                distance = abs(target-x)
                reach_penalty = max(0,distance-remaining*self.horizontal_speed+2)*50
                risk = 0
                for h in hazards:
                    if h['category'] in ('Fish','Bear') or abs(h['y']-(self.GROUND[row]-2))>8:
                        continue
                    hx = h['x']+h.get('velocity',0)*remaining
                    separation = abs((target+4)-(hx+h['width']/2))
                    risk += max(0,18-separation)*30
                aim = 120 if self.progress>=12 else 90
                cost = distance*0.25+reach_penalty+risk+abs(target-aim)*0.08- min(target-lo,hi-target)*0.8
                if future:
                    next_rows = [n for n in (row-1,row+1) if 1<=n<=4]
                    if self.progress>=16 and row==1:
                        next_rows = []
                    next_cost = 10000
                    for n in next_rows:
                        for lo2,hi2 in self.segments(n-1,remaining+8,ice):
                            if lo2>hi2:
                                continue
                            d2 = max(lo2-target,target-hi2,0)
                            c2 = max(0,d2-(8*self.horizontal_speed-2))*25+d2*0.2
                            next_cost = min(next_cost,c2)
                    if next_rows:
                        cost += min(next_cost,1000)*0.6
                if best is None or cost<best[0]:
                    best = (cost,target)
        return (best[1],best[0]) if best else (x,10000)

    def shore_safe(self,bear,target=122):
        v = bear.get('velocity',0)
        if abs(v)<1:
            return False
        for t in range(3,15):
            phase = (bear['x']-26+v*t)%228
            bx = 26+(phase if phase<=114 else 228-phase)
            if abs((target+4)-(bx+10))<26:
                return False
        return True

    def stand(self,row,x,target,ice,hazards):
        candidates = []
        segments = list(self.segments(row-1,1,ice))
        for horizontal in (-1,0,1):
            px = x+self.speeds[row-1]+horizontal*2
            margin = max((min(px-lo,hi-px) for lo,hi in segments),default=-100)
            risk = 0
            for h in hazards:
                if h['category'] in ('Fish','Bear') or abs(h['y']-(self.GROUND[row]-2))>8:
                    continue
                hx = h['x']+h.get('velocity',0)
                risk += max(0,16-abs((px+4)-(hx+h['width']/2)))*20
            cost = max(0,1-margin)*50 + risk + abs(px-target)*0.1 - min(margin,4)
            candidates.append((cost,abs(horizontal),horizontal,margin))
        result = min(candidates)
        return (3 if result[2]>0 else 4 if result[2]<0 else 0),result[3]

    def act(self, observation):
        self.step = observation.get('episode_step',self.step+1)
        p, ice, hazards, hud = self.read(observation)
        if p is None:
            self.absent = True
            return 0
        if self.absent:
            self.level += 1
            self.horizontal_speed = min(8.5,2+(self.level-1)*0.5)
            self.absent = False
            self.jump = None
            self.motion_history = []
        self.update_motion(ice,hazards)
        lives = hud.get('Lives',3)
        progress = hud.get('IglooProgress',0)
        if self.lives is not None and lives<self.lives:
            self.jump = None
            self.motion_history = []
            magnitude = sum(abs(v) for v in self.speeds)/4
            self.speeds = [-magnitude,magnitude,-magnitude,magnitude]
        if progress<self.progress and progress==0:
            self.jump = None
        self.lives = lives
        self.progress = progress
        x,y = p['x'],p['y']
        self.stall = self.stall+1 if self.last_player==(x,y) else 0
        self.last_player = (x,y)
        if self.jump is not None:
            self.jump['elapsed'] += 1
            if self.jump['elapsed']>=8:
                self.jump = None
                if y not in self.GROUND:
                    return 0
            else:
                remaining = 8-self.jump['elapsed']
                target,_ = self.landing(self.jump['row'],x,remaining,ice,hazards)
                dx = target-x
                tolerance = max(1.2,self.horizontal_speed*0.48)
                horizontal = 1 if dx>tolerance else -1 if dx<-tolerance else 0
                self.note = ('air',self.jump['row'],remaining,round(target,1))
                return self.action(self.jump['direction'],horizontal)
        if y not in self.GROUND:
            self.note = ('wait',x,y)
            if self.stall>10:
                if y<56:
                    if x<116:
                        return 6
                    return 2
                return 5 if y<84 else 2
            return 0
        row = self.GROUND.index(y)
        if progress>=16:
            if row==0:
                self.note = ('igloo',x,y)
                bears = [h for h in hazards if h['category']=='Bear']
                if bears and (x<112 or not self.shore_safe(bears[0],x)):
                    next_row = 1
                    target,cost = self.landing(1,x,8,ice,hazards)
                    self.jump = {'row':1,'direction':1,'elapsed':0}
                    dx = target-x
                    tolerance = max(1.2,self.horizontal_speed*0.48)
                    return self.action(1,1 if dx>tolerance else -1 if dx<-tolerance else 0)
                if x<120:
                    return 3
                if x>126:
                    return 4
                return 2
            bears = [h for h in hazards if h['category']=='Bear']
            if row==1 and bears:
                safe = any(lo-3<=x+2<=hi+1 for lo,hi in self.segments(0,1,ice))
                close = any(h['category'] not in ('Fish','Bear') and abs(h['y']-82)<8 and abs(h['x']-x)<22 for h in hazards)
                bear = bears[0]
                if x>=110 and self.shore_safe(bear):
                    next_row = 0
                elif not close:
                    self.note = ('position',x,124)
                    reverse = (x<118 and self.speeds[0]<0) or (x>125 and self.speeds[0]>0)
                    if reverse and self.step-self.last_fire>4:
                        self.last_fire = self.step
                        self.speeds[0] *= -1
                        return 1
                    action,margin = self.stand(1,x,122,ice,hazards)
                    return action
                else:
                    next_row = 2
            else:
                next_row = row-1
        elif row==0:
            next_row = 1
        else:
            candidates = [n for n in (row-1,row+1) if 1<=n<=4]
            ranked = []
            for n in candidates:
                target,cost = self.landing(n,x,8,ice,hazards)
                white = any(b['category']=='IceWhite' for b in ice[n-1])
                white_rows = [r+1 for r in range(4) if any(b['category']=='IceWhite' for b in ice[r])]
                nearest = min((abs(n-w) for w in white_rows),default=0)
                cost += nearest*18 + (0 if white else 20)
                cost += 0 if n-row==self.heading else 2
                ranked.append((cost,n))
            next_row = min(ranked)[1]
        direction = 1 if next_row>row else -1
        self.heading = direction
        target,cost = self.landing(next_row,x,8,ice,hazards)
        if cost>45 and row>0:
            direction_x = 1 if target>x else -1
            px = x+direction_x*2+self.speeds[row-1]
            safe = any(lo<=px<=hi for lo,hi in self.segments(row-1,1,ice))
            close = any(h['category'] not in ('Fish','Bear') and abs(h['y']-(y-2))<8 and abs(h['x']-x)<20 for h in hazards)
            if safe and not close:
                self.note = ('adjust',row,round(target,1),round(cost,1))
                return 3 if direction_x>0 else 4
            if not close:
                self.note = ('hold',row,round(target,1),round(cost,1))
                if self.speeds[row-1]*direction_x<0 and self.step-self.last_fire>8:
                    self.last_fire = self.step
                    self.speeds[row-1] *= -1
                    return 1
                action,margin = self.stand(row,x,x,ice,hazards)
                return action
        self.jump = {'row':next_row,'direction':direction,'elapsed':0}
        self.note = ('jump',row,next_row,round(target,1),round(cost,1))
        dx = target-x
        tolerance = max(1.2,self.horizontal_speed*0.48)
        horizontal = 1 if dx>tolerance else -1 if dx<-tolerance else 0
        return self.action(direction,horizontal)

    @staticmethod
    def action(direction,horizontal):
        if direction<0:
            return 6 if horizontal>0 else 7 if horizontal<0 else 2
        return 8 if horizontal>0 else 9 if horizontal<0 else 5

    def explain(self):
        return self.note
