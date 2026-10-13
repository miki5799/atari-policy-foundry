class Policy:
    rows=(98,122,147,172)
    land=(56,84,109,134,159)
    def __init__(self): self.reset()
    def reset(self):
        self.row=0; self.dest=1; self.phase=0; self.direction=1
        self.lives=None; self.progress=0; self.prev_ice={}; self.prev_h={}
        self.vel={1:-0.5,2:0.5,3:-0.5,4:0.5}; self.hvel={}; self.wait=0
        self.last=None

    def update(self,objects):
        self.ice={r:[o for o in objects if o['category'].startswith('Ice') and o['y']==self.rows[r-1]] for r in range(1,5)}
        self.haz={r:[o for o in objects if o['category'] in ('SnowGoose','Crab','Clam') and abs(o['y']-(self.rows[r-1]-16))<=2] for r in range(1,5)}
        self.haz[0]=[o for o in objects if o['category']=='Bear']
        for r,boxes in self.ice.items():
            ds=[]
            old=self.prev_ice.get(r,[])
            for b in boxes:
                if b['width']>=10:
                    d=min((b['x']-a['x'] for a in old if a['width']==b['width']),key=abs,default=99)
                    if abs(d)<4: ds.append(d)
            if ds: self.vel[r]=0.7*self.vel[r]+0.3*sum(ds)/len(ds)
        for r,boxes in self.haz.items():
            ds=[]
            for b in boxes:
                old=[a for a in self.prev_h.get(r,[]) if a['category']==b['category']]
                d=min((b['x']-a['x'] for a in old),key=abs,default=99)
                if abs(d)<5: ds.append(d)
            if ds: self.hvel[r]=0.6*self.hvel.get(r,sum(ds)/len(ds))+0.4*sum(ds)/len(ds)
        self.prev_ice=self.ice; self.prev_h=self.haz

    def intervals(self,r,t):
        boxes=self.ice.get(r,[])
        typical=max((b['width'] for b in boxes),default=24)
        result=[]
        for b in boxes:
            lo=b['x']; hi=lo+b['width']
            if lo==8: lo=hi-typical
            if hi==160: hi=lo+typical
            lo+=self.vel[r]*t; hi+=self.vel[r]*t
            for shift in (-152,0,152):
                a=max(10,lo+shift+3); z=min(154,hi+shift-3)
                if z>=a: result.append((a,z))
        return result

    def risk(self,r,c,t):
        risk=0
        for b in self.haz.get(r,[]):
            h=b['x']+b['width']/2+self.hvel.get(r,0)*t
            safe=14 if r else 22
            if r==0:
                h=b['x']+b['width']/2
                safe+=max(1.5,abs(self.hvel.get(0,0)))*(t+3)
            risk+=max(0,safe-abs(c-h))*40
        return risk

    def choose(self,r,x,t,complete=False):
        ranges=self.intervals(r,t) if r else [(126,129)] if complete and self.haz[0] else [(16,140)]
        drift=self.vel.get(self.row,0)*t
        lo_reach=x+drift-1.8*t; hi_reach=x+drift+1.8*t
        choices=[]
        for lo,hi in ranges:
            for c in (lo,(lo+hi)/2,hi,max(lo,min(hi,x+drift)),max(lo,min(hi,126)) if complete else (lo+hi)/2):
                miss=max(0,lo_reach-c,c-hi_reach)
                risk=self.risk(r,c,t)
                goal=abs(c-126)*2.0 if complete else abs(c-82)*0.05
                score=abs(c-x-drift)+0.1*abs(c-(lo+hi)/2)+risk+100*miss+goal
                choices.append((score,c,miss,risk))
        return min(choices) if choices else (10000,80,100,100)

    def act(self,observation):
        objects=observation['objects']
        p=next((o for o in objects if o['category']=='Player'),None)
        hud={o['category']:o['value'] for o in objects if o['hud']}
        if p is None: return 0
        lives=hud.get('Lives',3); progress=hud.get('IglooProgress',0)
        if (self.lives is not None and lives<self.lives) or progress<self.progress:
            self.row=0; self.dest=1; self.phase=1 if p['y']==51 else 0; self.direction=1
            self.wait=0; self.prev_ice={}; self.prev_h={}
        self.lives=lives; self.progress=progress
        self.update(objects)
        x=p['x']+4; complete=progress>=16
        if self.phase>=6 and p['y']==self.land[self.dest]:
            self.row=self.dest; self.phase=0; self.wait=0
        if self.phase==0:
            if self.row==0 and complete and (not self.haz[0] or x>=124):
                if p['x']<122: return 3
                if p['x']>125: return 4
                return 2
            preferred=self.row-1 if complete and self.row>1 else self.row+self.direction
            if self.row==0: preferred=1
            elif self.row==4: preferred=3
            elif self.row==1: preferred=0 if complete else 2
            alternatives=[preferred]
            for r in (self.row-1,self.row+1):
                if 0<=r<=4 and r not in alternatives: alternatives.append(r)
            options=[]
            for r in alternatives:
                choice=self.choose(r,x,8,complete)
                score,c,miss,risk=choice
                bonus=0 if r==preferred else 18
                if complete: bonus+=abs(r)*20
                if r==0 and not complete: bonus+=60
                options.append((score+bonus,r,c,miss,risk))
            best=min(options)
            viable=[q for q in options if q[3]<1 and q[4]<1]
            if viable:
                best=min(viable)
            elif self.row and self.wait<40 and self.risk(self.row,x,1)<1:
                # Reposition on the current floe while the destination moves into reach.
                self.wait+=1
                ranges=self.intervals(self.row,1)
                containing=[(a,b) for a,b in ranges if a-2<=x<=b+2]
                if containing:
                    a,b=min(containing,key=lambda ab:abs((ab[0]+ab[1])/2-x))
                    goal=best[2] if complete else x
                    target=max(a+1,min(b-1,goal))
                    return 3 if target>x+1.2 else 4 if target<x-1.2 else 0
            self.dest=best[1]; self.direction=1 if self.dest>self.row else -1
        remaining=max(1,8-self.phase)
        target=self.choose(self.dest,x,remaining,complete)[1]
        horizontal=1 if target>x+1 else -1 if target<x-1 else 0
        self.phase+=1
        self.last=(self.row,self.dest,self.phase,target)
        return ({-1:9,0:5,1:8} if self.direction>0 else {-1:7,0:2,1:6})[horizontal]

    def explain(self):
        return {'row':self.row,'destination':self.dest,'phase':self.phase,'wait':self.wait,'choice':self.last}
