class Policy:
    MARGIN = 5
    CENTER = 80
    LOOKAHEAD = 2

    def __init__(self):
        self.reset()

    def reset(self):
        self.last_step = -1
        self.row = 0
        self.jump = None
        self.ice_history = []
        self.vel = [-0.5,0.5,-0.5,0.5]
        self.hazards = []
        self.lives = 3
        self.progress = 0
        self.score = 0
        self.level = 1
        self.round = 1
        self.direction = 1
        self.target_x = 64
        self.speed = 2
        self.fire_step = -100
        self.spawn_pending = False

    def act(self, observation):
        step = observation.get('episode_step',0)
        if step <= self.last_step:
            self.reset()
        objs = observation.get('objects',[])
        hud = {o['category']:o['value'] for o in objs if o.get('hud')}
        p = next((o for o in objs if o['category']=='Player'),None)
        if p is None:
            self.last_step = step
            self.jump = None
            self.row = 0
            self.ice_history = []
            self.spawn_pending = True
            return 0
        x,y=p['x'],p['y']
        lives=hud.get('Lives',self.lives)
        progress=hud.get('IglooProgress',self.progress)
        score=hud.get('PlayerScore',self.score)
        spawned = lives < self.lives or self.spawn_pending
        if self.spawn_pending:
            self.round += 1
        self.spawn_pending=False
        if spawned or progress < self.progress:
            self.jump=None
            self.row=min(range(5),key=lambda r:abs(y-[56,84,109,134,159][r]))
            self.ice_history=[]
            self.direction=1
            speed=0.5+0.125*(self.round-1)
            self.vel=[-speed,speed,-speed,speed]
        if progress>self.progress:
            points=(score-self.score)//(progress-self.progress)
            if 10<=points<=90 and points%10==0:
                self.round=max(self.round,points//10)
        self.level=self.round
        self.speed = 2 + 0.5*(self.level-1)
        self.lives,self.progress,self.score=lives,progress,score
        if spawned:
            self.last_step=step
            return 0
        ice=[[] for _ in range(4)]
        for o in objs:
            if o['category'] in ('IceWhite','IceBlue'):
                r=min(range(4),key=lambda r:abs(o['y']-[98,122,147,172][r]))
                ice[r].append(o)
        ice=[self.group_ice(row) for row in ice]
        self.ice_history.append((step,ice))
        self.ice_history=self.ice_history[-9:]
        if len(self.ice_history)==9:
            os,old=self.ice_history[0]
            for r in range(4):
                aa=[o for o in old[r] if o['width']>=12 and 22<o['x']<120]
                bb=[o for o in ice[r] if o['width']>=12]
                if aa and bb:
                    a=aa[0]
                    expected=a['x']+self.vel[r]*(step-os)
                    b=min(bb,key=lambda o:abs(o['x']-expected))
                    delta=b['x']-a['x']
                    if abs(delta/(step-os)-self.vel[r])<0.3:
                        self.vel[r]=delta/max(1,step-os)
        hazards=[]
        for o in objs:
            if o['category'] in ('SnowGoose','Crab','Clam','Bear'):
                default=3+0.5*max(0,self.level-4) if o['category']=='Bear' else 0.75+(self.level-1)*0.25
                v=default if o['x']<80 else -default
                matching=[(a,av) for a,av in self.hazards if a['category']==o['category'] and a['y']==o['y']]
                if matching:
                    a,av=min(matching,key=lambda av:abs(av[0]['x']-o['x']))
                    dx=o['x']-a['x']
                    if abs(dx)<10:
                        v=av*0.7+dx*0.3
                hazards.append((o,v))
        self.hazards=hazards
        self.ice=ice
        self.last_step=step
        if self.jump:
            target,start=self.jump
            elapsed=step-start
            if elapsed>=8:
                self.row=target
                self.jump=None
                if abs(y-[56,84,109,134,159][target])>3:
                    self.row=min(range(5),key=lambda r:abs(y-[56,84,109,134,159][r]))
            else:
                return self.steer(x,self.target_x,self.speed)
        if self.row==0 and progress>=16:
            bear=next((o for o in objs if o['category']=='Bear'),None)
            if 114<=x<=132:
                return 6 if x<121 else 7 if x>123 else 2
            if not bear:
                return self.steer(x,122)
        if self.row==1 and progress>=16 and self.vel[0]<0 and step-self.fire_step>12:
            self.fire_step=step
            self.ice_history=[]
            self.vel[0]=-self.vel[0]
            return 1
        white=sum((1<<r) for r in range(4) if any(o['category']=='IceWhite' for o in ice[r]))
        options=self.options(self.row,x,0,white,progress>=16)
        scored=[]
        for target,tx,value,newwhite in options:
            future=self.options(target,tx,8,newwhite,progress>=16)
            follow=max((a[2] for a in future),default=-45)
            score=value+0.65*follow
            scored.append((score,target,tx))
        if scored:
            value,target,tx=max(scored)
            self.target_x=tx
            self.jump=target,step
            if target>self.row:
                self.direction=1
            elif target<self.row:
                self.direction=-1
            a=self.steer(x,tx,self.speed)
            return (8 if a==3 else 9 if a==4 else 5) if target>self.row else (6 if a==3 else 7 if a==4 else 2)
        if self.row:
            cur=[o for o in ice[self.row-1] if o['x']-1<=x+4<=o['x']+o['width']+1]
            if cur:
                c=cur[0]
                tx=c['x']+c['width']/2-4
                if progress>=16:
                    tx=min(c['x']+c['width']-8,max(c['x'],122))
                return self.steer(x,tx)
        return 0

    def options(self,row,x,time,white,complete):
        result=[]
        targets=[r for r in (row-1,row+1) if 1<=r<=4]
        if row==0:
            targets=[1]
        elif row==1:
            targets=[0,2]
        for target in targets:
            if target==0:
                bear=any(h['category']=='Bear' for h,v in self.hazards)
                reach=self.speed*8-2
                tx=min(x+reach,max(x-reach,122)) if complete else x
                if complete and bear and abs(tx-122)>2:
                    continue
                safe=min(self.danger(0,x+max(-self.speed*t,min(self.speed*t,tx-x)),time+t) for t in range(1,10))
                if safe<self.MARGIN+2:
                    continue
                value=180-abs(tx-122) if complete else -35
                result.append((0,tx,value,white))
                continue
            drift=self.vel[(target if target<row else row)-1] if row else 0
            predicted=x+drift*8
            reach=self.speed*8-2
            intervals=self.intervals(target,time+8)
            for lo,hi in intervals:
                if hi-lo<9:
                    continue
                a,b=lo-1,hi-7
                candidates=[(a+b)/2,max(a,min(b,predicted)),a+2,b-2]
                for tx in candidates:
                    tx=max(a,min(b,tx))
                    if abs(tx-predicted)>reach:
                        continue
                    safety=self.danger(target,tx,time+8)
                    if safety<self.MARGIN:
                        continue
                    if row==0:
                        shore_safety=min(self.danger(0,x+max(-self.speed*t,min(self.speed*t,tx-x)),time+t) for t in range(1,6))
                        if shore_safety<self.MARGIN+2:
                            continue
                    newwhite=white & ~(1<<(target-1))
                    gain=100 if white & (1<<(target-1)) else 0
                    if not newwhite:
                        newwhite=15
                    if complete:
                        value=100*(row-target)-abs(tx-122)*0.6
                    else:
                        distance=min((abs(target-(r+1)) for r in range(4) if newwhite&(1<<r)),default=0)
                        value=gain-distance*13-abs(tx-self.CENTER)*0.12
                        value-=2 if (target-row)*self.direction<0 else 0
                    value-=abs(tx-predicted)*0.25
                    value+=min(30,safety)*0.05
                    result.append((target,tx,value,newwhite))
        return result

    @staticmethod
    def group_ice(objects):
        if not objects or max(o['width'] for o in objects)>12:
            return objects
        starts=[]
        for o in objects:
            s=o['x'] if o['x']!=8 or o['width']==12 else 8+o['width']-12
            s=8+(s-8)%152
            if not any(abs(s-a)<1 for a in starts):
                starts.append(s)
        starts.sort()
        if len(starts)!=6:
            return objects
        pairings=[]
        for offset in (0,1):
            pairs=[]
            cost=0
            for i in range(3):
                a=starts[(offset+2*i)%6]
                b=starts[(offset+2*i+1)%6]
                gap=(b-a)%152
                cost+=(gap-12)**2
                center=8+(a+gap/2+6-8)%152
                pairs.append(center)
            pairings.append((cost,pairs))
        cost,centers=min(pairings)
        if cost>120:
            return objects
        result=[]
        color=objects[0]['category']
        for center in centers:
            start=8+(center-12-8)%152
            result.append({'category':color,'x':start,'width':min(24,160-start)})
            if start+24>160:
                result.append({'category':color,'x':8,'width':start+24-160})
        return result

    def intervals(self,row,time):
        objects=self.ice[row-1]
        if not objects:
            return []
        width=max(o['width'] for o in objects)
        starts=[]
        for o in objects:
            start=o['x']
            if start==8 and o['width']<width:
                start=8+o['width']-width
            start=8+(start-8+self.vel[row-1]*time)%152
            if any(abs(start-s)<1 for s in starts):
                continue
            starts.append(start)
        intervals=[]
        for s in starts:
            intervals.append((s,min(160,s+width)))
            if s+width>160:
                intervals.append((8,s+width-152))
        return intervals

    def danger(self,row,x,time):
        safety=200
        for h,v in self.hazards:
            if row==0:
                if h['category']!='Bear':
                    continue
                hx=h['x']+v*(time+1)
                while hx<26 or hx>140:
                    hx=52-hx if hx<26 else 280-hx
            else:
                if h['category']=='Bear' or abs(h['y']-[82,107,132,157][row-1])>9:
                    continue
                hx=h['x']+v*time
                if hx<-10 or hx>160:
                    continue
            gap=max(hx-(x+8),x-(hx+h['width']))
            safety=min(safety,gap)
        return safety

    @staticmethod
    def steer(x,target,speed=2):
        tolerance=max(1,speed/2)
        return 3 if x<target-tolerance else 4 if x>target+tolerance else 0

    def explain(self):
        return {'row':self.row,'jump':self.jump,'target_x':round(self.target_x,2),'vel':self.vel,'level':self.level}
