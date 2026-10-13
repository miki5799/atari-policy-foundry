from collections import deque


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.row = -1
        self.dest = None
        self.remaining = 0
        self.target = 76.0
        self.last_ice = None
        self.last_hazards = None
        self.delta = [deque(maxlen=8) for _ in range(4)]
        self.hdelta = [deque(maxlen=8) for _ in range(4)]
        self.vel = [-.5,.5,-.5,.5]
        self.hvel = [.75,.75,.75,-.75]
        self.lives = 3
        self.progress = 0
        self.ice = [[] for _ in range(4)]
        self.hazards = [[] for _ in range(4)]
        self.fish = [[] for _ in range(4)]
        self.white = [True]*4
        self.steps = 0
        self.last_y = 56
        self.waiting = 0
        self.bear = None
        self.bear_vel = 3.
        self.level = 1
        self.in_igloo = False
        self.air_speed = 2.
        self.segment_history = [deque(maxlen=9) for _ in range(4)]
        self.segment_vel = [{} for _ in range(4)]
        self.bear_deltas = deque(maxlen=8)

    def update(self, observation):
        objects=observation['objects']
        player=next((v for v in objects if v['category']=='Player'),None)
        hud={v['category']:v['value'] for v in objects if v['hud']}
        bear=next((v for v in objects if v['category']=='Bear'),None)
        if bear and self.bear:
            d=bear['x']-self.bear['x']
            if .5<abs(d)<24:
                if d*self.bear_vel<0:self.bear_deltas.clear()
                self.bear_deltas.append(d)
                self.bear_vel=sum(self.bear_deltas)/len(self.bear_deltas)
                if self.level>=20:
                    self.bear_vel=(1.+.5*self.level)*(1 if d>0 else -1)
        self.bear=bear
        ice=[[] for _ in range(4)]
        hazards=[[] for _ in range(4)]
        fish=[[] for _ in range(4)]
        for v in objects:
            c=v['category']
            if c in ('IceWhite','IceBlue'):
                r=min(range(4),key=lambda r:abs(v['y']-[98,122,147,172][r]))
                ice[r].append(v)
            elif c in ('SnowGoose','Crab','Clam','Fish'):
                r=min(range(4),key=lambda r:abs(v['y']-[82,107,132,157][r]))
                (fish if c=='Fish' else hazards)[r].append(v)
        died=hud.get('Lives',3)<self.lives
        newlevel=hud.get('IglooProgress',0)<self.progress
        if player is None:
            self.in_igloo=True
        elif self.in_igloo:
            self.in_igloo=False
            self.level+=1
            self.air_speed=2.+.5*(self.level-1)
            self.segment_history=[deque(maxlen=9) for _ in range(4)]
        if died or newlevel:
            self.row=-1
            self.dest=None
            self.remaining=0
            self.waiting=0
            self.last_ice=None
            self.last_hazards=None
            self.delta=[deque(maxlen=8) for _ in range(4)]
            self.hdelta=[deque(maxlen=8) for _ in range(4)]
        if self.last_ice:
            for r in range(4):
                diffs=[]
                for v in ice[r]:
                    if v['width']<10:continue
                    old=[a for a in self.last_ice[r] if a['width']==v['width']]
                    if old:
                        a=min(old,key=lambda a:abs(a['x']-v['x']))
                        d=v['x']-a['x']
                        if abs(d)<5:diffs.append(d)
                if diffs:
                    self.delta[r].append(sorted(diffs)[len(diffs)//2])
                    self.vel[r]=sum(self.delta[r])/len(self.delta[r])
                diffs=[]
                for v in hazards[r]:
                    old=[a for a in self.last_hazards[r] if a['category']==v['category']]
                    if old:
                        a=min(old,key=lambda a:abs(a['x']-v['x']))
                        d=v['x']-a['x']
                        if abs(d)<7:diffs.append(d)
                if diffs:
                    self.hdelta[r].append(sorted(diffs)[len(diffs)//2])
                    self.hvel[r]=sum(self.hdelta[r])/len(self.hdelta[r])
        self.last_ice=ice
        self.last_hazards=hazards
        self.ice=ice
        for r in range(4):
            self.segment_history[r].append(ice[r])
            speeds={}
            for v in ice[r]:
                if v['width']<10:continue
                now=v
                total=0.
                count=0
                for old in list(self.segment_history[r])[-2::-1]:
                    matches=[a for a in old if a['width']==now['width'] and abs(a['x']-now['x'])<6]
                    if not matches:break
                    a=min(matches,key=lambda a:abs(a['x']-now['x']))
                    total+=now['x']-a['x']
                    count+=1
                    now=a
                if count:speeds[v['x']]=total/count
            self.segment_vel[r]=speeds
        self.hazards=hazards
        self.fish=fish
        self.white=[any(v['category']=='IceWhite' for v in row) for row in ice]
        self.lives=hud.get('Lives',3)
        self.progress=hud.get('IglooProgress',0)
        return player,hud

    def bear_position(self,t):
        if not self.bear:return None
        bx=self.bear['x']+self.bear_vel*t
        while bx<26 or bx>140:
            if bx<26:bx=52-bx
            if bx>140:bx=280-bx
        return bx+10

    def intervals(self,r,t,safe=True):
        if r==-1:
            if self.bear and self.progress>=16:
                # Land directly by the doorway, limiting time on the bear's shore.
                parts=[(124.,128.)]
            else:parts=[(12.,148.)]
            if self.bear and safe:
                bx=self.bear_position(t)
                left=bx-23;right=bx+23
                new=[]
                for a,b in parts:
                    if right<a or left>b:new.append((a,b))
                    else:
                        if a<left:new.append((a,left))
                        if right<b:new.append((right,b))
                parts=new
            return parts
        ice=self.ice[r]
        width=max((v['width'] for v in ice),default=24)
        intervals=[]
        for v in ice:
            start=v['x']
            if start==8 and v['width']<width:
                start=8+v['width']-width
            for shift in (-152,0,152):
                velocity=self.segment_vel[r].get(v['x'],self.vel[r])
                lo=max(12.,start+shift+velocity*t+3)
                hi=min(148.,start+shift+velocity*t+width-3)
                if lo>hi:continue
                parts=[(lo,hi)]
                if safe:
                    for h in self.hazards[r]:
                        hx=h['x']+h['width']/2+self.hvel[r]*t
                        margin=13+min(3,t*.06)
                        left=hx-margin;right=hx+margin
                        new=[]
                        for a,b in parts:
                            if right<a or left>b:new.append((a,b))
                            else:
                                if a<left:new.append((a,left))
                                if right<b:new.append((right,b))
                        parts=new
                intervals.extend(parts)
        return intervals

    def endpoints(self,r,x,dest,t,n=8):
        carry=self.vel[min(r,dest)] if r>=0 and dest>=0 else 0
        natural=x+carry*n
        lo_reach=natural-self.air_speed*n+1
        hi_reach=natural+self.air_speed*n-1
        results=[]
        for lo,hi in self.intervals(dest,t+n):
            lo=max(lo,lo_reach);hi=min(hi,hi_reach)
            if lo>hi:continue
            pts=[(lo+hi)/2,max(lo,min(hi,natural)),max(lo,min(hi,126 if self.progress>=16 else 80))]
            for p in pts:
                safe=True
                if dest==-1 and self.bear:
                    for dt in range(1,n+1):
                        px=x+(p-x)*dt/n
                        if abs(px-self.bear_position(t+dt))<24:
                            safe=False
                            break
                    if safe and self.progress>=16:
                        for dt in range(1,int(abs(p-126)/2)+3):
                            px=min(126,p+2*dt) if p<126 else max(126,p-2*dt)
                            if abs(px-self.bear_position(t+n+dt))<24:
                                safe=False
                                break
                if safe and all(abs(p-q)>1 for q in results):results.append(p)
        return results,natural

    def plan(self,r,x):
        white_mask=sum((1<<i) for i,w in enumerate(self.white) if w)
        beam=[(0.,r,x,0,white_mask,0,None,None)]
        best=None
        for depth in range(3):
            candidates=[]
            for score,row,px,t,mask,hits,first_dest,first_target in beam:
                for dest in (row-1,row+1):
                    if dest< -1 or dest>3:continue
                    if self.bear and dest==-1 and self.progress<16:continue
                    points,natural=self.endpoints(row,px,dest,t)
                    for tx in points:
                        m=mask;nh=hits
                        gain=0
                        if self.progress<16 and dest>=0 and mask&(1<<dest):
                            gain=12
                            nh+=1
                            m=mask&~(1<<dest)
                            if m==0:m=15
                        value=score+gain-.035*abs(tx-natural)-.45
                        if self.progress>=16:
                            value+=3*(row-dest)
                            value-=.3*abs(tx-126)
                            if dest==-1:
                                value+=25
                                if self.bear:
                                    bx=self.bear_position(t+8)
                                    if abs(tx-bx)<26:value-=100
                        else:
                            goal=min((abs(dest-i) for i in range(4) if m&(1<<i)),default=0)
                            value-=.5*goal
                            value-=.005*abs(tx-80)
                            if self.bear and dest==-1:value-=8
                        fd=dest if first_dest is None else first_dest
                        ft=tx if first_dest is None else first_target
                        candidates.append((value,dest,tx,t+8,m,nh,fd,ft))
            if not candidates:break
            candidates.sort(key=lambda v:v[0],reverse=True)
            beam=candidates[:24]
            best=beam[0]
        if best is None:return None
        return best[6],best[7]

    def act(self,observation):
        player,hud=self.update(observation)
        if player is None:return 0
        x=player['x']+4.
        y=player['y']
        self.steps+=1
        if self.remaining:
            self.remaining-=1
            if self.remaining==0:
                self.row=self.dest
                self.dest=None
        if not self.remaining:
            grounds=[56,84,109,134,159]
            if y in grounds:self.row=grounds.index(y)-1
            if self.progress>=16 and self.row==-1:
                safe_walk=True
                if self.bear:
                    for t in range(1,int(abs(x-126)/2)+3):
                        px=min(126,x+2*t) if x<126 else max(126,x-2*t)
                        if abs(px-self.bear_position(t))<22:
                            safe_walk=False
                            break
                if safe_walk or 124<=x<=128:
                    if x<125:return 3
                    if x>127:return 4
                    return 2
            result=self.plan(self.row,x)
            if result is None:
                self.waiting+=1
                choices=[]
                for h in (-1,0,1):
                    nx=x+(self.vel[self.row] if self.row>=0 else 0)+2*h
                    if any(a<=nx<=b for a,b in self.intervals(self.row,1)):
                        dist=min((abs(nx-(a+b)/2) for dest in (self.row-1,self.row+1) if -1<=dest<=3 for a,b in self.intervals(dest,8)),default=100)
                        choices.append((dist,h))
                h=min(choices)[1] if choices else 0
                return 3 if h>0 else 4 if h<0 else 0
            self.dest,self.target=result
            self.remaining=8
            self.waiting=0
        dest=self.dest
        carry=self.vel[min(self.row,dest)] if self.row>=0 and dest>=0 else 0
        natural=x+carry*self.remaining
        safe=self.intervals(dest,self.remaining)
        pts=[]
        for a,b in safe:
            a=max(a,natural-self.air_speed*self.remaining)
            b=min(b,natural+self.air_speed*self.remaining)
            if a<=b:
                tx=max(a,min(b,self.target))
                pts.append((abs(tx-self.target)+.1*abs(tx-natural),tx))
        if pts:self.target=min(pts)[1]
        dx=self.target-natural
        threshold=max(1,self.air_speed*.45)
        h=1 if dx>threshold else -1 if dx< -threshold else 0
        up=dest<self.row
        return (6 if h>0 else 7 if h<0 else 2) if up else (8 if h>0 else 9 if h<0 else 5)

    def explain(self):
        return {'row':self.row,'dest':self.dest,'remaining':self.remaining,'target':self.target,'speeds':self.vel,'hazard_speeds':self.hvel,'waiting':self.waiting}
