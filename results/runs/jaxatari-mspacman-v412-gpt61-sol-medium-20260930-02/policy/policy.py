import math
import heapq
from collections import deque

DIRS = ((2,0,-2),(3,2,0),(4,-2,0),(5,0,2))
class Policy:
 def __init__(self): self.reset()
 def reset(self):
  self.signature=None; self.graph={}; self.previous=None; self.action=3; self.visits={}; self.t=0; self.fright_start=None; self.last_fright=0; self.white_seen=False; self.expiry=0; self.powers={}; self.last_named={}; self.heading=4
 def build(self,walls):
  free=set()
  for y in range(6,172,2):
   for x in range(6,156,2):
    if not any(x+5>w['x'] and x-5<w['x']+w['width'] and y+5>w['y'] and y-5<w['y']+w['height'] for w in walls): free.add((x,y))
  self.graph={p:[(a,(p[0]+dx,p[1]+dy)) for a,dx,dy in DIRS if (p[0]+dx,p[1]+dy) in free] for p in free}
  for y in (58,106):
   if (6,y) in free and (154,y) in free:
    self.graph[(6,y)].append((4,(154,y))); self.graph[(154,y)].append((3,(6,y)))
  self.nodes=list(free); self.near_cache={}
 def nearest(self,x,y):
  k=(x,y)
  if k not in self.near_cache: self.near_cache[k]=min(self.nodes,key=lambda p:(p[0]-x)**2+(p[1]-y)**2)
  return self.near_cache[k]
 def act(self,o):
  self.t+=1
  objects=o['objects']; players=[z for z in objects if z['category']=='Player']
  if not players: return self.action
  walls=[z for z in objects if z['category']=='Wall']
  sig=tuple((z['x'],z['y'],z['width'],z['height']) for z in walls)
  if sig!=self.signature:
   self.signature=sig; self.build(walls); self.visits={}; self.powers={}
  if not self.graph: return 3
  pl=players[0]; x,y=pl['x']+5,pl['y']+5
  if self.previous:
   dx,dy=x-self.previous[0],y-self.previous[1]
   if 0<abs(dx)+abs(dy)<=8:
    self.heading=3 if dx>0 else 4 if dx<0 else 5 if dy>0 else 2
  start=self.nearest(x,y)
  self.visits[start]=self.visits.get(start,0)+1
  fright=sum(z['category'] in ('BlueGhost','WhiteGhost') for z in objects)
  if fright and not self.last_fright:
   self.fright_start=self.t; self.expiry=self.t+85; self.white_seen=False
  if any(z['category']=='WhiteGhost' for z in objects) and not self.white_seen:
   self.expiry=self.t+20; self.white_seen=True
  self.last_fright=fright
  remaining=max(0,self.expiry-self.t) if fright else 0
  ghosts=[(z['x']+4.5,z['y']+5) for z in objects if z['category'] in ('Blinky','Pinky','Inky','Sue')]
  gdmap={}; queue=deque()
  named={z['category']:(z['x']+4.5,z['y']+5) for z in objects if z['category'] in ('Blinky','Pinky','Inky','Sue')}
  for c,(gx,gy) in named.items():
   gp=self.nearest(gx,gy); old=self.last_named.get(c)
   if old:
    dx,dy=gx-old[0],gy-old[1]
    heading=3 if dx>0 else 4 if dx<0 else 5 if dy>0 else 2 if dy<0 else None
    for _ in range(2):
     ahead=next((gq for a,gq in self.graph[gp] if a==heading),None)
     if ahead is None: break
     gp=ahead
   gdmap[gp]=0; queue.append(gp)
  self.last_named=named
  while queue:
   gp=queue.popleft(); dd=gdmap[gp]+2
   if dd>60: continue
   for _,gq in self.graph[gp]:
    if gq not in gdmap: gdmap[gq]=dd; queue.append(gq)
  urgent=gdmap.get(start,999)<36
  critical=gdmap.get(start,999)<25
  targets={}; pill_nodes=set()
  for z in objects:
   if z['category']=='PowerPellet':
    pp=self.nearest(z['x']+z['width']/2,z['y']+z['height']/2); self.powers[pp]=1
  for pp in list(self.powers):
   if abs(pp[0]-x)+abs(pp[1]-y)<7: del self.powers[pp]
   else:
    pill_nodes.add(pp)
    if (gdmap.get(pp,999)<70 or urgent) and (remaining<25 or critical): targets[pp]=120
  for z in objects:
   c=z['category']
   if c=='BlueGhost' and remaining<=22: continue
   if c not in ('Pellet','PowerPellet','Cherry','Strawberry','Orange','Pretzel','Apple','Pear','Banana','BlueGhost'): continue
   zx,zy=z['x']+z['width']/2,z['y']+z['height']/2
   p=self.nearest(zx,zy)
   if abs(p[0]-zx)+abs(p[1]-zy)>3: continue
   if c=='PowerPellet':
    pill_nodes.add(p)
    if (gdmap.get(p,999)>=70 and not urgent) or (remaining>=25 and not critical): continue
   value=10 if c=='Pellet' else 65 if c=='PowerPellet' else 180 if c=='BlueGhost' else 150
   targets[p]=max(targets.get(p,0),value)
  heap=[(0,start,0)]; dist={start:0}; best=None; bestscore=-1e9; bestgoal=None; parents={}
  while heap:
   d,p,first=heapq.heappop(heap)
   if d!=dist[p]: continue
   if d>1200: break
   if p in targets and first:
    score=targets[p]/(d+8)
    if score>bestscore: bestscore=score; best=first; bestgoal=p
   for a,q in self.graph[p]:
    gd=gdmap.get(q,999)
    danger= max(0,24-gd)**2 * .12
    reverse={2:5,5:2,3:4,4:3}
    inertia=14 if not first and a==reverse.get(self.action) else 0
    pillcost=70 if q in pill_nodes and ((gdmap.get(q,999)>=70 and not urgent) or (remaining>=25 and not critical)) else 0
    nd=d+2+danger+pillcost+min(self.visits.get(q,0),20)*.025+inertia
    if nd<dist.get(q,1e9):
     dist[q]=nd; parents[q]=(p,a); heapq.heappush(heap,(nd,q,first or a))
  if best is None:
   opts=self.graph[start]
   best=max(opts,key=lambda aq:min((abs(aq[1][0]-gx)+abs(aq[1][1]-gy) for gx,gy in ghosts),default=999)-self.visits.get(aq[1],0))[0] if opts else 3
  if bestgoal:
   route=[]; node=bestgoal
   while node!=start and node in parents:
    prev,a=parents[node]; route.append((a,node)); node=prev
   route.reverse()
   if route:
    first=route[0][0]
    for i,(a,node) in enumerate(route[:4]):
     if a!=first:
      if i*2<=4 and first==self.heading and a!={2:5,5:2,3:4,4:3}[first]: best=a
      break
  self.previous=(x,y); self.action=best
  return best
