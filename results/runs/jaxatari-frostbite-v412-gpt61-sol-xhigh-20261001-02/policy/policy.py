"""Public-object Frostbite policy, with memory for motion and jump timing."""
from collections import deque

class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.remaining=0
        self.origin=-1
        self.dest=0
        self.direction=1
        self.target=72
        self.last_objects=None
        self.vel=[-0.5,0.5,-0.5,0.5]
        self.shifts=[deque(maxlen=8) for _ in range(4)]
        self.hvel={}
        self.last_lives=3
        self.last_progress=0
        self.level=1
        self.absent=False
        self.mode='build'
        self.waiting=0
        self.goal=0
        self.fire_cooldown=0

    def update(self,objects):
        ice=[[o for o in objects if o['category'].startswith('Ice') and o['y']==yy] for yy in (98,122,147,172)]
        if self.last_objects is not None:
            for i,g in enumerate(ice):
                old=[o for o in self.last_objects if o['category'].startswith('Ice') and o['y']==(98,122,147,172)[i]]
                shifts=[]
                for o in g:
                    if o['x']==8 or o['x']+o['width']==160:
                        continue
                    ds=[o['x']-a['x'] for a in old if a['width']==o['width'] and a['x']!=8]
                    if ds:
                        d=min(ds,key=abs)
                        if abs(d)<=5:
                            shifts.append(d)
                if shifts:
                    shifts.sort()
                    self.shifts[i].append(shifts[len(shifts)//2])
                    self.vel[i]=sum(self.shifts[i])/len(self.shifts[i])
            for o in objects:
                if o['category'] not in ('SnowGoose','Crab','Clam','Fish','Bear'):
                    continue
                key=(o['category'],o['y'])
                old=[a for a in self.last_objects if a['category']==o['category'] and a['y']==o['y']]
                if old:
                    dx=min((o['x']-a['x'] for a in old),key=abs)
                    if abs(dx)<8 and 0<o['x']<159:
                        self.hvel[key]=0.5*self.hvel.get(key,dx)+0.5*dx
        self.last_objects=objects
        return ice

    def ice_intervals(self,ice,row,t):
        group=ice[row]
        size=max((o['width'] for o in group),default=24)
        intervals=[]
        for o in group:
            left=o['x']
            width=o['width']
            if left==8 and width<size:
                left=left+width-size
                width=size
            elif left+width==160 and width<size:
                width=size
            left+=self.vel[row]*t
            for wrap in (-152,0,152):
                lo=max(8,left+wrap)
                hi=min(160,left+wrap+width)
                if hi-lo>=6:
                    intervals.append((lo,hi))
        return intervals

    def hazard_cost(self,objects,row,x,t):
        cost=0
        for h in objects:
            if h['category'] not in ('SnowGoose','Crab','Clam') or abs(h['y']-(82,107,132,157)[row])>7:
                continue
            v=self.hvel.get((h['category'],h['y']),0)
            hx=h['x']+v*t
            dist=abs(x-hx)
            cost+=max(0,13-dist)*100
            cost+=max(0,22-dist)*0.6
        return cost

    def drift(self,row,t,origin=None):
        origin=self.origin if origin is None else origin
        source=self.vel[origin] if origin>=0 else 0
        target=self.vel[row] if row>=0 else 0
        if row>origin:
            return source*max(0,t-1)+target
        return target*t+(source-target if t==8 else 0)

    def landing(self,objects,ice,row,x,t,desired=None,offset=0,origin=None,all_points=False):
        speed=2+max(0,self.level-1)*0.4
        reachable=speed*t
        expected=x+self.drift(row,t,origin)
        candidates=[]
        for lo,hi in self.ice_intervals(ice,row,t+offset):
            a,b=lo,hi-8
            if a>b:
                continue
            center=(a+b)/2
            points=[center,max(a,min(b,expected)),a,b]+[float(z) for z in range(int(a)+1,int(b),2)]
            for xx in points:
                if xx<10 or xx>146:
                    continue
                distance=abs(xx-expected)
                cost=max(0,distance-reachable+1)*150
                cost+=self.hazard_cost(objects,row,xx,t+offset)
                cost+=distance*0.8+abs(xx-center)*0.12
                cost+=max(0,24-xx)*0.15+max(0,xx-134)*0.15
                if desired is not None:
                    cost+=abs(xx-desired)*0.4
                candidates.append((cost,xx))
        candidates.sort()
        if all_points:
            return candidates
        return candidates[0] if candidates else (10000,x)

    def act(self,observation):
        objects=observation['objects']
        hud={o['category']:o['value'] for o in objects if o['hud']}
        p=next((o for o in objects if o['category']=='Player'),None)
        if p is None:
            self.absent=True
            self.remaining=0
            return 0
        if self.absent:
            self.level+=1
            self.last_objects=None
            self.shifts=[deque(maxlen=8) for _ in range(4)]
            self.remaining=0
            self.absent=False
        ice=self.update(objects)
        x,y=p['x'],p['y']
        life=hud.get('Lives',3)
        progress=hud.get('IglooProgress',0)
        if life<self.last_lives:
            self.remaining=0
            self.waiting=0
            self.last_objects=None
            self.shifts=[deque(maxlen=8) for _ in range(4)]
        self.last_lives=life
        self.last_progress=progress
        self.fire_cooldown=max(0,self.fire_cooldown-1)
        if self.remaining:
            self.remaining-=1
        if not self.remaining:
            resting=(56,84,109,134,159)
            row=min(range(5),key=lambda i:abs(y-resting[i]))-1
            if abs(y-resting[row+1])>2:
                return 2
            self.origin=row
            if row==-1 and progress>=16:
                bear=next((o for o in objects if o['category']=='Bear'),None)
                if bear is None or x>=116:
                    return 3 if x<120 else 4 if x>124 else 2
                self.dest=0
                self.direction=1
                self.remaining=8
                _,self.target=self.landing(objects,ice,0,x,8)
                error=self.target-x-self.drift(0,8)
                return 8 if error>1 else 9 if error<-1 else 5
            if row==0 and progress>=16:
                speed=2+max(0,self.level-1)*0.4
                bear=next((o for o in objects if o['category']=='Bear'),None)
                clear=True
                if bear:
                    bv=self.hvel.get(('Bear',56),0)
                    for tt in range(3,12):
                        bx=bear['x']+bv*tt
                        if bx>140:bx=280-bx
                        if bx<26:bx=52-bx
                        px=max(120,min(122,x+speed*tt)) if tt>=8 else min(122,x+speed*tt)
                        if abs(px-bx)<28:
                            clear=False
                if clear and 122-x<=speed*8-2 and x<133:
                    self.dest=-1
                    self.direction=-1
                    self.target=122
                    self.remaining=8
                    error=self.target-x-self.drift(-1,8)
                    return 6 if error>1 else 7 if error<-1 else 2
                risk=self.hazard_cost(objects,0,x,2)
                if risk<100:
                    flip=(x<106 and self.vel[0]<0) or (x>130 and self.vel[0]>0)
                    if flip and not self.fire_cooldown:
                        self.fire_cooldown=4
                        self.vel[0]=-self.vel[0]
                        self.shifts[0].clear()
                        self.last_objects=None
                        return 1
                    return 0
            whites=[i for i,g in enumerate(ice) if any(o['category']=='IceWhite' for o in g)]
            choices=[]
            for dest in (row-1,row+1):
                if dest<-1 or dest>3 or dest==-1:
                    continue
                if dest==-1:
                    c,tx=0,124
                else:
                    points=self.landing(objects,ice,dest,x,8,124 if progress>=16 else None,all_points=True)
                    planned=[]
                    for cc,xx in points[:8]:
                        next_costs=[]
                        for nd in (dest-1,dest+1):
                            if 0<=nd<=3:
                                nc,_=self.landing(objects,ice,nd,xx,8,offset=8,origin=dest)
                                next_costs.append(nc)
                            elif nd==-1 and progress>=16:
                                next_costs.append(0)
                        planned.append((cc+0.6*min(next_costs,default=1000),xx))
                    c,tx=min(planned) if planned else (10000,x)
                    if progress>=16:
                        c+=40*max(0,dest-row)
                    else:
                        if dest not in whites:
                            c+=6
                        other=[abs(w-dest) for w in whites if w!=row]
                        c+=min(other,default=0)*3
                        if row not in (-1,3) and (dest-row)*self.direction<0:
                            c+=1
                choices.append((c,dest,tx))
            if not choices:
                return 0
            cost,self.dest,self.target=min(choices)
            if cost>100 and row>=0 and self.hazard_cost(objects,row,x,1)<100:
                move=1 if self.target>x else -1
                nx=x+move*(2+max(0,self.level-1)*0.4)+self.vel[row]
                safe=any(lo<=nx<=hi-8 for lo,hi in self.ice_intervals(ice,row,1))
                if safe and self.hazard_cost(objects,row,nx,1)<100:
                    return 3 if move>0 else 4
                return 0
            self.direction=1 if self.dest>row else -1
            self.remaining=8
            self.waiting=0
        if self.dest>=0:
            c,target=self.landing(objects,ice,self.dest,x,self.remaining,self.target)
            self.target=target
        else:
            self.target=122
        error=self.target-x-self.drift(self.dest,self.remaining)
        horizontal=1 if error>1 else -1 if error<-1 else 0
        if self.direction>0:
            return 8 if horizontal>0 else 9 if horizontal<0 else 5
        return 6 if horizontal>0 else 7 if horizontal<0 else 2

    def explain(self):
        return dict(origin=self.origin,dest=self.dest,remaining=self.remaining,target=self.target,vel=self.vel,level=self.level)

def make_policy():
    return Policy()
