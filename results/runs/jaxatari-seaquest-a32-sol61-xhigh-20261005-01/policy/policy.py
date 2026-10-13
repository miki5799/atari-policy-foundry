"""Seaquest controller using public object motion and short route searches."""


class Policy:
    ACTIONS = ((1,0,0),(10,0,-1),(11,1,0),(12,-1,0),(13,0,1),
               (14,1,-1),(15,-1,-1),(16,1,1),(17,-1,1))
    HORIZON = 6
    BEAM = 16

    def __init__(self):
        self.reset()

    def reset(self):
        self.previous=[]
        self.facing=1
        self.returning=False
        self.last_lives=3
        # Difficulty persists after a life loss, so retain these between lives.
        self.speeds={'Diver':1.0,'Shark':1.3,'Submarine':1.3,
                     'EnemyMissile':4.5,'SurfaceSubmarine':1.0,'PlayerMissile':20.0}
        self.info={}

    def track(self,objects):
        tracks=[]
        used=set()
        samples={}
        for o in objects:
            cat=o['category']
            if cat not in ('Diver','Shark','Submarine','SurfaceSubmarine','EnemyMissile','PlayerMissile'):
                continue
            candidates=[(abs(o['x']-p[0]['x']-p[1])+4*abs(o['y']-p[0]['y']),i,p)
                        for i,p in enumerate(self.previous) if i not in used and p[0]['category']==cat
                        and abs(o['y']-p[0]['y'])<9 and abs(o['x']-p[0]['x'])<26]
            if candidates:
                _,i,p=min(candidates)
                used.add(i)
                delta=o['x']-p[0]['x']
                vx=delta*.65+p[1]*.35 if delta*p[1]>=0 else delta
                if .25<abs(delta)<13 and 3<o['x']<157 and 3<p[0]['x']<157:
                    samples.setdefault(cat,[]).append(abs(delta))
                vy=(o['y']-p[0]['y'])*.6+p[2]*.4
                if cat=='PlayerMissile':
                    delta=o['x']-p[0]['x']
                    vx=20*(1 if delta>0 else -1) if abs(delta)==20 else 20*self.facing
            else:
                speed=self.speeds[cat]
                direction=(1 if o['x']<80 else -1)
                if cat=='EnemyMissile':
                    subs=[p for p in tracks if p[0]['category']=='Submarine' and abs(p[0]['y']+4-o['y'])<3]
                    if subs:
                        origin=min(subs,key=lambda p:abs(p[0]['x']-o['x']))
                        direction=1 if origin[1]>0 else -1
                if cat=='PlayerMissile':direction=self.facing
                vx=direction*speed
                vy=0
            tracks.append((o,vx,vy))
        for cat,values in samples.items():
            values.sort()
            median=values[len(values)//2]
            self.speeds[cat]=self.speeds[cat]*.75+median*.25
        self.previous=tracks
        return tracks

    def act(self,observation):
        objects=observation['objects']
        hud={o['category']:o['value'] for o in objects if o['hud']}
        player=next((o for o in objects if o['category']=='Player'),None)
        if player is None:return 1
        x,y=player['x'],player['y']
        oxygen=hud.get('OxygenBar',64)
        carried=hud.get('CollectedDivers',0)
        lives=hud.get('Lives',3)
        if lives<self.last_lives:
            self.returning=False
            self.facing=1
        self.last_lives=lives
        tracked=self.track(objects)
        enemies=[p for p in tracked if p[0]['category'] in ('Shark','Submarine','SurfaceSubmarine','EnemyMissile')]
        divers=[p for p in tracked if p[0]['category']=='Diver']
        shots=[p for p in tracked if p[0]['category']=='PlayerMissile']
        if carried==6 or oxygen < 7+(y-46)/32:self.returning=True
        if y<=46:
            self.returning=False
            if oxygen<64:return 1
        target=None
        surface_patrol=None
        if self.returning and carried:
            tx,ty=x,46
            # Reach a location that also remains safe while oxygen refills.
            patrols=[p for p in enemies if p[0]['category']=='SurfaceSubmarine']
            if patrols:
                patrol,pv,_=patrols[0]
                pv=-1 if abs(pv)<.5 else pv
                surface_patrol=(patrol,pv)
                arrival=(y-46)/4
                for _ in range(3):
                    ex=patrol['x']+pv*arrival
                    if pv<0:
                        low=ex+pv*33-19
                        high=ex+patrol['width']+3
                    else:
                        low=ex-19
                        high=ex+pv*33+patrol['width']+3
                    safe=[]
                    if low>=21:safe.append(max(21,min(x,low)))
                    if high<=134:safe.append(min(134,max(x,high)))
                    if safe:tx=min(safe,key=lambda z:abs(z-x))
                    arrival=max((y-46)/4,abs(tx-x)/4)
            mode='surface'
        elif divers and carried<6:
            choices=[]
            # Test interception windows instead of chasing faster divers.
            for i,(d,v,_) in enumerate(divers):
                vertical=max(0,(d['y']-10-y)/4,(y-d['y']-10)/4)
                for half in range(int(vertical*2),81):
                    t=half/2
                    ex=d['x']+v*t
                    left=max(21,x-4*t,ex-15)
                    right=min(134,x+4*t,ex+7)
                    if left<=right and 0<=ex<=160:
                        ix=max(left,min(right,d['x']-4+v*t))
                        distance=4*t+.12*abs(d['y']-3-y)
                        choices.append((distance,i,ix,d['y']-3))
                        break
            if choices:
                _,target,tx,ty=min(choices)
                mode='diver'
            else:
                tx,ty=76,66
                mode='wait'
        else:
            tx,ty=76,66
            mode='wait'
        horizon=8 if self.speeds["Shark"]>4.5 else self.HORIZON
        beam_width=24 if horizon>self.HORIZON else self.BEAM
        frames=horizon*4
        predicted=[]
        for k in range(frames+1):
            es=[]
            for o,vx,vy in enemies:
                ey=o['y']
                if o['category']=='Shark':
                    base=min((70.5,94.5,118.5,138.5),key=lambda z:abs(z-ey))
                    ey=max(base-3.5,min(base+3.5,ey+vy*k/4))
                es.append((o['x']+vx*k/4,ey,o['width'],o['height'],o['category']=='EnemyMissile'))
            predicted.append(es)
        ds=[(d['x'],d['y'],v) for d,v,_ in divers]
        missile=None
        if shots:
            o,v,_=shots[0]
            missile=(float(o['x']),float(o['y']),1 if v>0 else -1)
        beam=[(float(x),float(y),self.facing,missile,0,0,0.0,1)]
        # Search movement and torpedo trajectories at native frame resolution.
        best_action=1
        for depth in range(horizon):
            candidates={}
            for sx,sy,face,bullet,killed,rescued,pathcost,first in beam:
                for action,dx,dy in self.ACTIONS:
                    px,py=sx,sy
                    nf=dx or face
                    b=bullet
                    km=killed
                    rm=rescued
                    cost=pathcost+.04*(abs(dx)+abs(dy))
                    valid=True
                    for frame in range(1,5):
                        k=depth*4+frame
                        oldpx=px
                        oldpy=py
                        px=max(21,min(134,px+dx))
                        py=max(46,min(141,py+dy))
                        if py<=46 and y>46 and not self.returning:
                            valid=False
                            break
                        if py<=46 and oldpy>46 and surface_patrol is not None:
                            patrol,pv=surface_patrol
                            ex=patrol['x']+pv*k/4
                            minimum=ex+min(0,pv*33)
                            maximum=ex+max(0,pv*33)+patrol['width']
                            if px+19>=minimum and px-3<=maximum:
                                valid=False
                                break
                        if b is None:
                            b=(oldpx+8,py+7,face if frame==1 else nf)
                        bx,by,bd=b
                        by=py+7
                        bx+=5*bd
                        if bx < 0 or bx > 160:
                            b=None
                        else:
                            b=(bx,by,bd)
                        for ei,(ex,ey,ew,eh,is_missile) in enumerate(predicted[k]):
                            if km & (1<<ei):continue
                            margin=.5 if depth<2 else 1
                            if px+16+margin>=ex and px-margin<=ex+ew and py+11+margin>=ey and py-margin<=ey+eh:
                                valid=False
                                break
                            if b is not None and not is_missile and bx+8>ex and bx<ex+ew and ey<=by<ey+eh:
                                km|=1<<ei
                                b=None
                                cost-=3
                        if not valid:break
                        for di,(ox,oy,dv) in enumerate(ds):
                            if rm&(1<<di) or carried+rm.bit_count()>=6:continue
                            ex=ox+dv*k/4
                            if px+16>ex and px<ex+8 and py+11>oy and py<oy+11:
                                rm|=1<<di
                                cost-=65
                    if not valid:continue
                    if target is not None and not (rm&(1<<target)):
                        d=ds[target]
                        ntx=max(21,min(134,d[0]-4+d[2]*(depth+1)))
                    else:ntx=tx
                    distance=max(abs(px-ntx),abs(py-ty))+.3*(abs(px-ntx)+abs(py-ty))
                    if target is not None and rm&(1<<target):distance=0
                    danger=0.0
                    for ei,(ex,ey,ew,eh,_) in enumerate(predicted[(depth+1)*4]):
                        if km&(1<<ei):continue
                        gx=max(ex-px-16,px-ex-ew,0)
                        gy=max(ey-py-11,py-ey-eh,0)
                        if gx<10 and gy<6:danger+=.6*(10-gx)*(6-gy)
                    first_action=action if depth==0 else first
                    score=cost+distance+danger
                    state=(px,py,nf,b,km,rm,cost,first_action)
                    key=(px,py,nf,km,rm,None if b is None else (round(b[0]),round(b[1]),b[2]))
                    if key not in candidates or score<candidates[key][0]:candidates[key]=(score,state)
            if not candidates:break
            ranked=sorted(candidates.values(),key=lambda p:p[0])[:beam_width]
            best_action=ranked[0][1][-1]
            beam=[p[1] for p in ranked]
        dx=next(dx for a,dx,dy in self.ACTIONS if a==best_action)
        if dx:self.facing=dx
        self.info={'mode':mode,'target':[round(tx,1),ty],'oxygen':oxygen,'divers':carried}
        return best_action

    def explain(self):return self.info
