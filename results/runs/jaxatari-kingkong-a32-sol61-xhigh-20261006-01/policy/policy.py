class Policy:
    """Track visible bombs and time jumps from a stable platform position."""
    floors = (212, 188, 164, 140, 116, 92, 68, 44, 24)
    jump_time = 8
    right_route = True
    farming = True
    farm_x = 84

    def __init__(self):
        self.reset()

    def reset(self):
        self.previous_bombs = []
        self.bombs = []
        self.facing = 1
        self.jump_floor = None
        self.jump_age = 0
        self.prepare = False
        self.target_floor = None
        self.target = None
        self.reason = ''
        self.last_action=0

    def explain(self):
        return self.reason

    def track(self, objects):
        current = [(o['x'],o['y']) for o in objects if o['category'] in ('Bomb','MagicBomb')]
        previous = self.previous_bombs
        pairs = sorted((abs(a[0]-b[0])+abs(a[1]-b[1]),i,j)
                       for i,a in enumerate(current) for j,b in enumerate(previous))
        matches = {}
        used = set()
        for distance,i,j in pairs:
            if distance <= 10 and i not in matches and j not in used:
                matches[i]=j
                used.add(j)
        self.bombs=[]
        for i,(x,y) in enumerate(current):
            if i in matches:
                old=previous[matches[i]]
                vx,vy=x-old[0],y-old[1]
            else:
                vx,vy=0,0
            self.bombs.append((x,y,vx,vy))
        self.previous_bombs=current

    @staticmethod
    def predict(b,t):
        x,y,vx,vy=b
        x=x+4+vx*t
        while x>148 or x<12:
            if x>148: x=296-x
            if x<12: x=24-x
        return x,y+vy*t

    def ladder_safe(self,x,y,remaining=24):
        for b in self.bombs:
            for t in range(1,remaining+7):
                bx,by=self.predict(b,t)
                py=y-min(remaining,t)
                if abs(bx-x)<10 and abs((by-2)-py)<17:
                    return False
                if abs(bx-x)<10 and abs(b[1]-(y-22))<3 and t<remaining+5:
                    return False
        return True

    def start_jump(self,y):
        self.jump_floor=y
        self.jump_age=0
        self.prepare=True
        self.reason='prepare jump'
        return 0

    def act(self,observation):
        action=self.decide(observation)
        self.last_action=action
        return action

    def decide(self,observation):
        objects=observation['objects']
        self.track(objects)
        p=next((o for o in objects if o['category']=='Player'),None)
        if p is None:
            self.jump_floor=None
            self.prepare=False
            self.target_floor=None
            self.facing=1
            self.reason='startup'
            return 0
        x,y=p['x'],p['y']
        if y in self.floors and (self.jump_floor is None or self.prepare or self.jump_age>5):
            px=x+(3 if self.facing>0 else 5)
            for bx,by,vx,vy in self.bombs:
                d=bx+4-px
                if abs(by-(y+2))<=3 and abs(d)<=9 and (d*vx<0 or abs(d)<3):
                    if self.last_action in (3,4): self.facing=1
                    self.jump_floor=y
                    self.jump_age=0
                    self.prepare=False
                    self.reason='emergency jump'
                    return 1
        if self.prepare == 2:
            self.prepare = 1
            self.reason='prepare jump'
            return 0
        if self.prepare:
            self.prepare=False
            self.reason='start jump'
            return 1
        if self.jump_floor is not None:
            self.jump_age+=1
            if self.jump_age>2 and y==self.jump_floor:
                self.jump_floor=None
            elif self.jump_age<19:
                self.reason='jumping'
                return 0
            else:
                self.jump_floor=None
        if y not in self.floors:
            self.facing=1
            self.reason='air' if self.farming else 'climb'
            return 0 if self.farming else 2
        ladders=[o for o in objects if o['category']=='Ladder'
                 and abs(o['y']+o['height']-(y+13))<=1]
        px=x+(3 if self.facing>0 else 5)
        if self.target_floor!=y:
            if self.farming:
                self.target=self.farm_x
            elif ladders:
                if self.right_route:
                    ladder=max(ladders,key=lambda l:l['x'])
                else:
                    ladder=min(ladders,key=lambda l:abs(l['x']+4-px))
                self.target=ladder['x']+4
            else:
                self.target=96
            self.target_floor=y
        delta=self.target-px
        direction=0 if abs(delta)<=1 else (1 if delta>0 else -1)
        danger=False
        closest=None
        for b in self.bombs:
            bx,by,vx,vy=b
            if (abs(by-(y+2))<=4 or abs(by-(y-22))<=2) and vy==0:
                d=bx+4-px
                relative=vx-direction
                if d*relative<0 and 0<=-d/relative<=self.jump_time:
                    danger=True
                    if closest is None or abs(d)<abs(closest): closest=d
                if self.farming and d*vx<0 and abs(d/vx)<=10:
                    danger=True
                    if closest is None or abs(d)<abs(closest): closest=d
            elif vy and by<y+8:
                for t in range(1,7):
                    qx,qy=self.predict(b,t)
                    if abs(qx-(px+direction*t))<9 and abs(qy-2-y)<15:
                        danger=True
        segments=sorted((o['x'],o['x']+o['width']) for o in objects
                        if o['category']=='Platform' and abs(o['y']-(y+15))<=1)
        for a,b in zip(segments,segments[1:]):
            lo,hi=a[1],b[0]
            if hi>lo:
                distance=lo-px if direction>0 else px-hi
                if direction and 0<=distance<=6:
                    danger=True
        if danger:
            if self.farming and closest is not None:
                direction=1 if closest>0 else -1
            if direction and direction!=self.facing:
                self.facing=direction
                self.jump_floor=y
                self.jump_age=0
                self.prepare=2
                self.reason='face jump'
                return 3 if direction>0 else 4
            return self.start_jump(y)
        if direction==0:
            if self.farming:
                self.reason='wait for bomb'
                return 0
            if not self.ladder_safe(px,y):
                self.reason='wait below ladder'
                return 0
            self.reason='enter ladder'
            return 2
        self.facing=direction
        self.reason='walk'
        return 3 if direction>0 else 4
