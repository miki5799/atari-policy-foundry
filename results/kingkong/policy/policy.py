class Climber:
    jump_time = 6.0
    climb_safety = True
    prefer_right = True

    def __init__(self):
        self.reset()

    def reset(self):
        self.mode='walk'
        self.floor_y=212
        self.destination=188
        self.offset=0
        self.last_action=0
        self.last_y=212
        self.climb_wait=0
        self.bombs=[]

    def action(self,a):
        self.last_action=a
        return a

    def act(self,observation):
        objects=observation['objects']
        p=next((o for o in objects if o['category']=='Player'),None)
        if p is None:
            self.reset()
            return 0
        x,y=p['x'],p['y']
        if self.last_action==4: self.offset=3
        elif self.last_action in (3,1): self.offset=0
        elif self.last_action==2 and y<self.last_y: self.offset=2
        self.last_y=y
        logical_x=x+self.offset
        bombs=[o for o in objects if o['category'] in ('Bomb','MagicBomb')]
        tracked=[]
        for b in bombs:
            old=min((a for a in self.bombs if a['category']==b['category'] and abs(a['y']-b['y'])<=5 and abs(a['x']-b['x'])<=5),key=lambda a:abs(a['x']-b['x'])+abs(a['y']-b['y']),default=None)
            vx=b['x']-old['x'] if old else 0
            vy=b['y']-old['y'] if old else 0
            tracked.append(dict(b,vx=vx,vy=vy))
        self.bombs=tracked
        levels=(212,188,164,140,116,92,68,44,24)
        if self.mode=='climb':
            if y<=self.destination:
                self.mode='walk'
            else:
                self.climb_wait+=1
                if self.climb_wait<6 or y<self.floor_y:
                    return self.action(2)
                self.mode='walk'
        if self.mode=='jump':
            if y in levels:
                self.mode='walk'
            else:
                return self.action(0)
        if y not in levels:
            return self.action(0)
        self.floor_y=y
        if y==24:
            princess=next((o for o in objects if o['category']=='Princess'),None)
            target=princess['x'] if princess else 80
            return self.action(3 if logical_x<target else 4)
        ladders=[o for o in objects if o['category']=='Ladder' and abs(o['y']+o['height']-(y+13))<=3]
        if not ladders:
            return self.action(2)
        ladder=min(ladders,key=lambda o:abs(o['x']+2-logical_x))
        if self.prefer_right and y in (212,164,116,68):
            ladder=max(ladders,key=lambda o:o['x'])
        target=ladder['x']+2
        direction=1 if target>logical_x else -1
        for b in tracked:
            if abs(b['y']-(y+2))<=3 and b['vy']==0:
                delta=b['x']+3-logical_x
                relative=b['vx']-1
                if relative and delta*relative<0 and 1.5<=-delta/relative<=self.jump_time:
                    self.mode='jump'
                    return self.action(1)
        if abs(target-logical_x)<=1:
            destination=levels[levels.index(y)+1]
            danger=False
            if self.climb_safety:
                for b in tracked:
                    if abs(b['y']-(y+2))<=3 and b['vy']==0 and b['vx']:
                        t=(target-b['x']-3)/b['vx']
                        if -2<=t<=12: danger=True
                    if abs(b['y']-(destination+2))<=3 and b['vy']==0:
                        if b['vx']:
                            t=(target-b['x']-3)/b['vx']
                            if 4<=t<=30: danger=True
                        elif abs(b['x']+3-target)<10:
                            danger=True
                    if b['vy']>0 and abs(b['x']+3-target)<9 and y-30<=b['y']<=y+2:
                        danger=True
            if danger:
                return self.action(0)
            self.mode='climb'
            self.destination=destination
            self.climb_wait=0
            return self.action(2)
        platforms=sorted((o for o in objects if o['category']=='Platform' and o['y']==y+15),key=lambda o:o['x'])
        for a,b in zip(platforms,platforms[1:]):
            left,right=a['x']+a['width'],b['x']
            if direction>0 and 2<=left-logical_x<=7:
                self.mode='jump'
                return self.action(1)
        return self.action(3 if direction>0 else 4)



class Farmer:
    target_x=124
    trigger=4.0
    descend=True
    boundary_velocity=False

    def __init__(self): self.reset()

    def reset(self):
        self.offset=0
        self.last_action=0
        self.last_y=212
        self.bombs=[]
        self.mode='walk'
        self.floor=212
        self.destination=212
        self.wait=0

    def action(self,a):
        self.last_action=a
        return a

    def act(self,observation):
        objects=observation['objects']
        p=next((o for o in objects if o['category']=='Player'),None)
        if p is None:
            self.reset()
            return 0
        x,y=p['x'],p['y']
        if self.last_action==4:self.offset=3
        elif self.last_action in (3,1):self.offset=0
        elif self.last_action in (2,5) and y!=self.last_y:self.offset=2
        self.last_y=y
        px=x+self.offset
        current=[o for o in objects if o['category'] in ('Bomb','MagicBomb')]
        tracked=[]
        for b in current:
            old=min((a for a in self.bombs if a['category']==b['category'] and abs(a['x']-b['x'])<=8 and abs(a['y']-b['y'])<=9),key=lambda a:abs(a['x']+a['vx']-b['x'])+abs(a['y']+a['vy']-b['y']),default=None)
            tracked.append(dict(b,vx=b['x']-old['x'] if old else 0,vy=b['y']-old['y'] if old else 0))
        self.bombs=tracked
        levels=(212,188,164,140,116,92,68,44,24)
        if self.mode=='down':
            if y>=self.destination: self.mode='walk'
            else:return self.action(5)
        if self.mode=='jump':
            if y in levels:self.mode='walk'
            else:return self.action(0)
        if y not in levels:return self.action(0)
        self.floor=y
        for b in tracked:
            if abs(b['y']-y-2)<=3 and b['vy']==0:
                delta=b['x']+3-px
                rel=b['vx']-(0 if self.boundary_velocity and px>=144 else 1)
                if rel and delta*rel<0 and 1.0<=-delta/rel<=self.trigger:
                    self.mode='jump'
                    return self.action(1)
        if y<=44 and self.descend:
            ladders=[o for o in objects if o['category']=='Ladder' and abs(o['y']-(y+19))<=4]
            if not ladders:return self.action(5)
            target=min(ladders,key=lambda o:abs(o['x']+2-px))['x']+2
            if abs(target-px)<=1:
                self.mode='down'
                self.destination=levels[levels.index(y)-1]
                return self.action(5)
        else:target=self.target_x
        direction=1 if target>px else -1
        if abs(target-px)<=1:return self.action(0)
        platforms=sorted((o for o in objects if o['category']=='Platform' and o['y']==y+15),key=lambda o:o['x'])
        for a,b in zip(platforms,platforms[1:]):
            if direction>0 and 2<=a['x']+a['width']-px<=7:
                self.mode='jump'
                return self.action(1)
        return self.action(3 if direction>0 else 4)



class Policy:
    target_floor = 188
    def __init__(self):self.reset()
    def reset(self):
        self.climber=Climber()
        self.farmer=Farmer()
        self.farming=False
    def act(self,observation):
        p=next((o for o in observation['objects'] if o['category']=='Player'),None)
        if p is None:
            self.reset()
            return 0
        if not self.farming and p['y']<=self.target_floor:
            self.farming=True
            self.farmer.last_action=self.climber.last_action
            self.farmer.offset=self.climber.offset
        if self.farming:return self.farmer.act(observation)
        return self.climber.act(observation)
def make_policy():return Policy()
