import heapq
import math
from array import array

DIRS = (2,3,4,5)
OPP = {2:5,5:2,3:4,4:3}
DELTA = {2:(0,-1),3:(1,0),4:(-1,0),5:(0,1)}

class Policy:
    horizon=20
    beam_width=32
    ghost_reward=160
    risk_weight=3000
    def __init__(self):self.reset()
    def reset(self):
        self.signature=None
        self.tick=0
        self.prev_player=None
        self.direction=4
        self.prev_ghosts=[]
        self.powers={}
        self.power_age=10000
        self.was_powered=False
        self.score=0
        self.last_lives=2
        self.goal=None
        self.debug={}
        self.map_cache={}
        self.visits={}
        self.power_duration=76

    def build(self,walls):
        self.signature=tuple(walls)
        def free(x,y):
            return not any(x+4.9>a and x-4.9<a+w and y+4.9>b and y-4.9<b+h for a,b,w,h in walls)
        coarse=[(x,y) for y in range(10,172,12) for x in range(2,160,4) if free(x,y)]
        coarse_set=set(coarse)
        pixels=set(coarse)
        for x,y in coarse:
            if ((x+4)%160,y) in coarse_set:
                pixels.update(((x+k)%160,y) for k in range(1,4))
            if (x,y+12) in coarse_set and all(free(x,y+k) for k in range(1,12)):
                pixels.update((x,y+k) for k in range(1,12))
        self.points=sorted(pixels,key=lambda p:(p[1],p[0]))
        self.lookup={p:i for i,p in enumerate(self.points)}
        self.graph=[]
        for x,y in self.points:
            self.graph.append({a:self.lookup[((x+dx)%160,y+dy)] for a,(dx,dy) in DELTA.items() if ((x+dx)%160,y+dy) in self.lookup})
        self.map_cache={}
        self.coarse=coarse
        self.powers={}
        self.visits={}
        self.distance_cache={}
        self.move_cache={}

    def nearest(self,x,y):
        key=(int(round(x))%160,int(round(y)))
        if key in self.lookup:return self.lookup[key]
        if key not in self.map_cache:
            self.map_cache[key]=min(range(len(self.points)),key=lambda i:min(abs(self.points[i][0]-key[0]),160-abs(self.points[i][0]-key[0]))+abs(self.points[i][1]-key[1]))
        return self.map_cache[key]

    def distances(self,source):
        if source not in self.distance_cache:
            d=array('H',[10000])*len(self.points)
            d[source]=0
            q=[source]
            for u in q:
                for v in self.graph[u].values():
                    if d[v]==10000:
                        d[v]=d[u]+1
                        q.append(v)
            self.distance_cache[source]=d
        return self.distance_cache[source]

    def move(self,u,dr,a):
        key=(u,dr,a)
        if key not in self.move_cache:
            path=[]
            for _ in range(4):
                edges=self.graph[u]
                if a in edges and dr!=a:
                    dr=a
                    path.append(u)
                    continue
                if dr in edges:u=edges[dr]
                path.append(u)
            self.move_cache[key]=(u,dr,tuple(path))
        return self.move_cache[key]

    def predict(self,ghosts,player,dr):
        predictions=[[] for _ in range(self.horizon+1)]
        pd=self.distances(player)
        for identity,(c,g,gx,gy,gd) in enumerate(ghosts):
            blue=c in ('BlueGhost','WhiteGhost')
            if blue and self.power_age+self.horizon<self.power_duration:continue
            in_house=abs(gx-80)<5 and 58<gy<90
            states={(g,gd):1.0}
            for t in range(self.horizon+1):
                if in_house and t*4<gy-58:
                    predictions[t].append((80,max(58,gy-t*4),0.5 if gd else 0.2,identity))
                    continue
                if in_house:
                    g=self.nearest(80,58)
                    states={(g,2):1.0}
                    in_house=False
                if not blue or self.power_age+t>=self.power_duration:
                    predictions[t].extend((self.points[i][0],self.points[i][1],p,identity) for (i,d),p in states.items())
                frames=2 if blue and self.power_age+t<self.power_duration else 4
                for _ in range(frames):
                    new={}
                    for (u,d),prob in states.items():
                        edges=self.graph[u]
                        opts=[(a,v) for a,v in edges.items() if a!=OPP.get(d)]
                        if not opts:opts=list(edges.items())
                        if not opts:
                            new[u,d]=new.get((u,d),0)+prob
                            continue
                        if len(opts)>1:
                            best=min(pd[v] for a,v in opts)
                            weights=[1.0 if pd[v]==best else 0.14 for a,v in opts]
                            total=sum(weights)
                        else:weights=[1.0];total=1.0
                        for (a,v),w in zip(opts,weights):
                            new[v,a]=new.get((v,a),0)+prob*w/total
                    states={k:p for k,p in new.items() if p>0.015}
                    if len(states)>24:states=dict(sorted(states.items(),key=lambda z:-z[1])[:24])
        return predictions

    def act(self,observation):
        self.tick+=1
        objects=observation['objects']
        walls=[(o['x'],o['y'],o['width'],o['height']) for o in objects if o['category']=='Wall']
        if tuple(walls)!=self.signature:self.build(walls)
        po=next((o for o in objects if o['category']=='Player'),None)
        if not po or not self.points:return self.direction
        x=po['x']+5;y=po['y']+5
        if po['width']<10 and self.prev_player:
            x=(self.prev_player[0]+DELTA[self.direction][0]*4)%160
        if self.prev_player:
            dx=(x-self.prev_player[0]+80)%160-80;dy=y-self.prev_player[1]
            if dx or dy:
                if dy and (y-10)%12:self.direction=5 if dy>0 else 2
                else:self.direction=3 if dx>0 else 4 if dx<0 else 5 if dy>0 else 2
        self.prev_player=(x,y)
        player=self.nearest(x,y)
        pellets=set();fruit={};ghosts=[];visible_power=set()
        score=next((o['value'] for o in objects if o['category']=='PlayerScore'),self.score)
        lives=next((o['value'] for o in objects if o['category']=='Lives'),self.last_lives)
        if lives<self.last_lives:
            self.prev_ghosts=[]
            self.goal=None
        self.last_lives=lives
        for o in objects:
            c=o['category']
            if c in ('Pellet','PowerPellet'):
                px=o['x']+2;py=o['y']+(4 if c=='PowerPellet' else 1)
                i=self.nearest(px,py)
                nx,ny=self.points[i]
                if abs(nx-px)+abs(ny-py)<=3:
                    if c=='Pellet':pellets.add(i)
                    else:self.powers[i]=self.tick;visible_power.add(i)
            elif c in ('Cherry','Strawberry','Orange','Pretzel','Apple','Pear','Banana'):
                i=self.nearest(o['x']+o['width']/2,o['y']+o['height']/2)
                fruit[i]={'Cherry':100,'Strawberry':200,'Orange':500,'Pretzel':700,'Apple':1000,'Pear':2000,'Banana':5000}[c]
            elif c in ('Blinky','Pinky','Inky','Sue','BlueGhost','WhiteGhost'):
                gx=o['x']+5;gy=o['y']+5
                g=self.nearest(gx,gy)
                nx,ny=self.points[g]
                if abs(nx-gx)+abs(ny-gy)>6 and not(abs(gx-80)<5 and 58<gy<90):continue
                old=min(self.prev_ghosts,key=lambda z:(z[0]!=c)*1000+abs(z[2]-gx)+abs(z[3]-gy)) if self.prev_ghosts else None
                gd=None
                if old and abs(old[2]-gx)+abs(old[3]-gy)<=10:
                    dx=gx-old[2];dy=gy-old[3]
                    if dx or dy:
                        if dy and (gy-10)%12:gd=5 if dy>0 else 2
                        else:gd=3 if dx>0 else 4 if dx<0 else 5 if dy>0 else 2
                    else:gd=old[4]
                ghosts.append((c,g,gx,gy,gd))
        powered=any(c in ('BlueGhost','WhiteGhost') for c,g,gx,gy,gd in ghosts)
        if powered and (not self.was_powered or score-self.score==50):self.power_age=0
        else:self.power_age+=1
        if not powered and self.was_powered and self.power_age>40:
            self.power_duration=max(45,self.power_age-5)
        self.was_powered=powered
        self.score=score
        for i in list(self.powers):
            px,py=self.points[i]
            if abs(x-px)+abs(y-py)<4 and i not in visible_power:
                del self.powers[i]
        self.prev_ghosts=ghosts
        current_dist=self.distances(player)
        self.visits[player]=self.visits.get(player,0)+1
        danger=any(c not in ('BlueGhost','WhiteGhost') for c,*_ in ghosts)
        preds=self.predict(ghosts,player,self.direction)
        risk_cache={}
        def risk(u,t):
            key=(u,t)
            if key in risk_cache:return risk_cache[key]
            px,py=self.points[u]
            r=0
            for gx,gy,prob,identity in preds[t]:
                dx=min(abs(px-gx),160-abs(px-gx));dy=abs(py-gy)
                d2=dx*dx+dy*dy
                if d2<400:
                    r+=prob*(1.0 if d2<100 else math.exp(-(d2-100)/70)*0.35)
            risk_cache[key]=r
            return r
        # Static rewards and a distance potential guide a short search in control space.
        reward_nodes={i:10.0 for i in pellets}
        for i,v in fruit.items():reward_nodes[i]=min(v,1000)
        for i in self.powers:reward_nodes[i]=55.0 if not powered else 18.0
        candidates=[]
        for i in pellets:
            candidates.append((10/(current_dist[i]+8),i,10,'pellet'))
        for i in self.powers:
            candidates.append(((60 if not powered else 15)/(current_dist[i]+20),i,60 if not powered else 15,'power'))
        for i,v in fruit.items():candidates.append((min(v,1000)/(current_dist[i]+30),i,min(v,1000),'fruit'))
        if powered and self.power_age<55:
            for c,g,gx,gy,gd in ghosts:
                if c in ('BlueGhost','WhiteGhost'):
                    candidates.append((self.ghost_reward/(current_dist[g]+25),g,self.ghost_reward,'ghost'))
        candidates.sort(reverse=True)
        targets=candidates[:12]
        target_dists=[(self.distances(i),v,k,i) for val,i,v,k in targets]
        potential_cache={}
        def potential(u):
            if u not in potential_cache:
                potential_cache[u]=max((v*24/(d[u]+24) for d,v,k,i in target_dists),default=0)
            return potential_cache[u]
        # States carry path rewards, eaten objects, power acquired and the first input.
        beam=[(0.0,player,self.direction,frozenset(),False,None,0.0)]
        best=None
        for t in range(1,self.horizon+1):
            expanded=[]
            seen={}
            for _,u,dr,eaten,protected,first,base in beam:
                unique=set()
                for a in DIRS:
                    v,vd,path=self.move(u,dr,a)
                    if (v,vd) in unique:continue
                    unique.add((v,vd))
                    new_eaten=set(eaten)
                    bonus=0
                    immune=protected
                    for w in path:
                        if w in reward_nodes and w not in new_eaten:
                            bonus+=reward_nodes[w]
                            new_eaten.add(w)
                            if w in self.powers:immune=True
                    # Nearby sprite overlap can collect a dot before reaching its center.
                    rr=0 if immune else max(risk(w,t) for w in (path[1],path[3]))
                    nb=base+(bonus-self.risk_weight*rr-0.7)*(0.96**t)
                    value=nb+potential(v)*(0.96**t)
                    key=(v,vd,immune)
                    if seen.get(key,-1e20)>=value:continue
                    seen[key]=value
                    expanded.append((value,v,vd,frozenset(new_eaten),immune,a if first is None else first,nb))
            expanded.sort(key=lambda s:-s[0])
            beam=expanded[:self.beam_width]
            if not beam:break
            best=beam[0]
        action=best[5] if best else self.direction
        chosen=max(targets,default=(0,player,0,'none'))
        self.debug={'position':(x,y),'action':action,'kind':chosen[3],'goal':self.points[chosen[1]],'pellets':len(pellets),'powers':len(self.powers),'power_age':self.power_age,'value':round(best[0],2) if best else None}
        return int(action)

    def explain(self):return self.debug
