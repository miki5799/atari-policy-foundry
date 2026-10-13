class Policy:
    """Track jump phase and moving semantic landing boxes."""
    COMPLETE = 16
    def __init__(self): self.reset()
    def reset(self):
        self.row=0
        self.target=None
        self.age=0
        self.direction=1
        self.previous=None
        self.lives=None
        self.progress=0
        self.velocities={}
        self.samples=[]
        self.goal=64

    @staticmethod
    def ground(row): return [56,84,109,134,159][row]

    def motion(self,obs):
        t=obs['episode_step']
        objects=obs['objects']
        if self.samples and t-self.samples[0][0]>=8:
            old_t,old=self.samples.pop(0)
            dt=t-old_t
            for o in objects:
                cat=o['category']
                if cat not in ('IceWhite','IceBlue','SnowGoose','Clam','Crab','Bear','Fish'): continue
                key=('Ice' if cat.startswith('Ice') else cat,o['y'])
                if cat.startswith('Ice') and o['width']<20: continue
                matches=[p for p in old if ('Ice' if p['category'].startswith('Ice') else p['category'],p['y'])==key and (not cat.startswith('Ice') or p['width']>=20)]
                if matches:
                    p=min(matches,key=lambda p:abs(o['x']-p['x']))
                    v=(o['x']-p['x'])/dt
                    if abs(v)<5: self.velocities[key]=v
        self.samples.append((t,objects))

    def ice_velocity(self,row):
        return self.velocities.get(('Ice',[0,98,122,147,172][row]),-.5 if row%2 else .5)

    def landing(self,objects,x,row,horizon,source):
        if row==0:
            goal=122 if self.progress>=self.COMPLETE else x
            return abs(goal-x)*.1,goal
        iy=[0,98,122,147,172][row]
        vx=self.ice_velocity(row)
        carry=0
        lo_reach=x-2.5*horizon
        hi_reach=x+2.5*horizon
        options=[]
        for o in objects:
            if o['category'] not in ('IceWhite','IceBlue') or o['y']!=iy: continue
            lo=max(9,o['x']+vx*horizon,lo_reach)
            hi=min(143,o['x']+o['width']+vx*horizon-8,hi_reach)
            if lo>hi: continue
            for goal in (lo,hi,(lo+hi)/2,min(max(x+carry,lo),hi)):
                cost=.12*abs(goal-x)+.015*abs(goal-78)
                for h in objects:
                    if h['category'] not in ('SnowGoose','Crab','Clam') or abs(h['y']-(self.ground(row)-2))>5: continue
                    hv=self.velocities.get((h['category'],h['y']),.75 if h['x']<80 else -.75)
                    hx=h['x']+hv*horizon
                    distance=abs(goal+4-(hx+h['width']/2))
                    cost+=max(0,18-distance)*15
                options.append((cost,goal))
        return min(options) if options else (1000,x)

    def act(self,observation):
        objects=observation['objects']
        hud={o['category']:o['value'] for o in objects if o['hud']}
        player=next((o for o in objects if o['category']=='Player'),None)
        if player is None:return 0
        x,y=player['x'],player['y']
        if (self.lives is not None and hud['Lives']<self.lives) or hud['IglooProgress']<self.progress:
            self.row=0;self.target=None;self.age=0;self.direction=1;self.velocities={};self.samples=[]
        self.progress=hud['IglooProgress'];self.lives=hud['Lives']
        self.motion(observation)
        if self.target is not None:
            self.age+=1
            if self.age>=7 and y==self.ground(self.target):
                self.row=self.target;self.target=None;self.age=0
        if self.target is None:
            if self.progress>=self.COMPLETE:
                self.direction=-1
            elif self.row>=4:self.direction=-1
            elif self.row<=1:self.direction=1
            if self.row==0 and self.progress>=self.COMPLETE:
                self.goal=122
                return 3 if x<120 else 4 if x>124 else 2
            target=self.row+self.direction
            cost,goal=self.landing(objects,x,target,8,self.row)
            alternate=self.row-self.direction
            if cost>80 and 1<=alternate<=4:
                ac,ag=self.landing(objects,x,alternate,8,self.row)
                if ac+5<cost:
                    self.direction=-self.direction;target=alternate;cost,goal=ac,ag
            self.target=target;self.age=0
        horizon=max(1,8-self.age)
        _,self.goal=self.landing(objects,x,self.target,horizon,self.row)
        carry=0
        h=1 if self.goal>x+carry+.6 else -1 if self.goal<x+carry-.6 else 0
        return ({-1:7,0:2,1:6} if self.target<self.row else {-1:9,0:5,1:8})[h]

def make_policy():return Policy()
