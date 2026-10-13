WEIGHTS = {'Blinky': [0.1487153026344777, 0.38396148199534563, 0.6539750967930804, 0.009264424036456442, -0.00592574485054425, 0.14008566571370332, 0.07841746496100169, -0.12672887685254772, 0.36375798630383693, -0.22309974613437766, -0.14256084369012967, 0.0019026035206719874], 'Pinky': [0.3708280021276766, 0.16452064966666213, 0.6350184893200974, 0.2846035815326123, 0.0020852413165049575, -0.038590130679587394, -0.02317387177318496, -0.06406006347535959, 0.7679620621029362, -0.35117730244342404, -0.18748238540584847, -0.22930237425366526], 'Inky': [0.5703082395791752, 0.09861307007060469, 0.7222786480296929, 0.21161635639678744, 0.06104611519488712, 0.2757112454254724, 0.2238667181641123, 0.10453230290648342, 0.651495190167732, -0.2109759730318371, -0.2139328084390972, -0.22658640869680022], 'Sue': [0.17237504379403853, 0.07151228319095014, 0.39742620246634014, 0.12190630238193555, -0.059651735049439415, 0.2108269263463088, 0.037168669226028864, -0.1907066488292477, -0.5476036252096737, -0.3330339741767959, 0.0756787605815728, 0.8049588388048996]}
import math
import heapq
from collections import deque

GHOSTS = {'Blinky','Pinky','Inky','Sue'}
FRUITS = {'Cherry','Strawberry','Orange','Pretzel','Apple','Pear','Banana'}
DIRS = ((2,0,-2),(3,2,0),(4,-2,0),(5,0,2))

class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.signature = None
        self.graph = {}
        self.power = set()
        self.previous = None
        self.action = 3
        self.visits = {}
        self.stuck = 0
        self.note = {}
        self.snap = {}
        self.ghost_prev = {}
        self.moving = 0
        self.local_neighbors={}
        self.corner_distances=None

    def build(self, walls):
        self.graph = {}
        for x in range(0,160,2):
            for y in range(6,172,2):
                if not any(a-6 < x < a+w+6 and b-6 < y < b+h+6 for a,b,w,h in walls):
                    self.graph[(x,y)] = []
        for (x,y), edges in self.graph.items():
            for action,dx,dy in DIRS:
                q=((x+dx)%160,y+dy)
                if q in self.graph:
                    edges.append((q,action))
        self.power = set()
        self.visits = {}
        self.snap = {}
        self.local_neighbors={}
        self.corner_distances=None

    def nearest(self, p):
        if p in self.snap:
            return self.snap[p]
        q=(round(p[0]/2)*2,round(p[1]/2)*2)
        if q in self.graph:
            return q
        q=min(self.graph,key=lambda z:(z[0]-p[0])**2+(z[1]-p[1])**2)
        self.snap[p]=q
        return q

    def distances(self, nodes):
        d={q:0 for q in nodes}; todo=deque(nodes)
        while todo:
            q=todo.popleft()
            for v,a in self.graph[q]:
                if v not in d:
                    d[v]=d[q]+2; todo.append(v)
        return d

    def forecast(self, records, player, player_velocity):
        if self.corner_distances is None:
            self.corner_distances=[self.distances([self.nearest(point)]) for point in ((10,10),(150,10),(10,166),(150,166))]
        pd=self.distances([self.nearest(player)])
        cache={};opposite={2:5,5:2,3:4,4:3}
        risk=[{} for _ in range(7)]
        for category,start,heading in records:
            distribution={(start,heading):1.0}
            for tick in range(13):
                if tick%2==0:
                    field=risk[tick//2]
                    for (q,d),mass in distribution.items():
                        nearby=self.local_neighbors.get(q)
                        if nearby is None:
                            distances={q:0};todo=deque([q])
                            while todo:
                                here=todo.popleft()
                                if distances[here]>=10:continue
                                for v,a in self.graph[here]:
                                    if v not in distances:distances[v]=distances[here]+2;todo.append(v)
                            nearby=[(v,(1-d/12)**2) for v,d in distances.items()]
                            self.local_neighbors[q]=nearby
                        for v,weight in nearby:field[v]=field.get(v,0)+mass*weight
                if tick==12:break
                future={}
                for (q,d),mass in distribution.items():
                    key=(category,q,d)
                    options=cache.get(key)
                    if options is None:
                        edges=[(v,a) for v,a in self.graph[q] if a!=opposite.get(d)] or self.graph[q]
                        if len(edges)<=1:options=[(v,a,1.0) for v,a in edges]
                        else:
                            scores=[]
                            for v,a in edges:
                                ux=1 if a==3 else -1 if a==4 else 0;uy=1 if a==5 else -1 if a==2 else 0
                                f=[float(a==d),(pd.get(q,300)-pd.get(v,300))/2,
                                   max(-2,min(2,(player[0]-q[0])*ux/48+(player[1]-q[1])*uy/48)),
                                   max(-1,min(1,player_velocity[0]*ux/4+player_velocity[1]*uy/4))]
                                f += [(cd.get(q,300)-cd.get(v,300))/2 for cd in self.corner_distances]
                                f += [float(a==b) for b in (2,3,4,5)]
                                scores.append(sum(x*y for x,y in zip(WEIGHTS[category],f)))
                            peak=max(scores);weights=[math.exp(s-peak) for s in scores];total=sum(weights)
                            options=[(v,a,w/total) for (v,a),w in zip(edges,weights)]
                        cache[key]=options
                    for v,a,pr in options:
                        value=mass*pr
                        if value<.005:continue
                        future[(v,a)]=future.get((v,a),0)+value
                distribution=future
        return risk

    def act(self, observation):
        objects=observation['objects']
        walls=tuple((o['x'],o['y'],o['width'],o['height']) for o in objects if o['category']=='Wall')
        if walls and walls != self.signature:
            self.signature=walls; self.build(walls)
        player=next((o for o in objects if o['category']=='Player'),None)
        if not player or not self.graph:
            return self.action
        p=(player['x']+player['width']/2,player['y']+player['height']/2)
        player_velocity=(0,0)
        start=self.nearest(p)
        self.stuck=self.stuck+1 if p==self.previous else 0
        if self.previous is not None:
            dx=(p[0]-self.previous[0]+80)%160-80;dy=p[1]-self.previous[1]
            player_velocity=(dx,dy)
            if abs(dx)+abs(dy)>24:self.moving=0
            elif abs(dx)>abs(dy):self.moving=3 if dx>0 else 4
            elif dy:self.moving=5 if dy>0 else 2
        self.previous=p
        self.visits[start]=self.visits.get(start,0)+1
        food={}; ghosts=[]; blues=[]; ghost_motion=[]; now_ghosts={}; whites=set();normal_records=[]
        for o in objects:
            c=o['category']
            if c in GHOSTS or c in ('BlueGhost','WhiteGhost') or c in FRUITS or c in ('Pellet','PowerPellet'):
                point=(o['x']+o['width']/2,o['y']+o['height']/2)
                q=self.nearest(point)
                if c in GHOSTS:
                    now_ghosts[c]=point
                    if not (68 < point[0] < 92 and 68 < point[1] < 96):
                        ghosts.append(q)
                        prev=self.ghost_prev.get(c,point)
                        dx=(point[0]-prev[0]+80)%160-80;dy=point[1]-prev[1]
                        direction=3 if dx>0 else 4 if dx<0 else 5 if dy>0 else 2 if dy<0 else 0
                        ghost_motion.append((q,direction))
                        normal_records.append((c,q,direction))
                elif c in ('BlueGhost','WhiteGhost'):
                    blues.append(q)
                    if c=='WhiteGhost':whites.add(q)
                elif c=='PowerPellet':
                    self.power.add(q)
                elif c in FRUITS:
                    food[q]=80
                elif abs(q[0]-point[0])+abs(q[1]-point[1]) <= 3:
                    food[q]=10
        for q in list(self.power):
            if abs(q[0]-p[0])+abs(q[1]-p[1]) < 7:
                self.power.discard(q)
            else:
                food[q]=50
        self.ghost_prev=now_ghosts
        gd={q:0 for q,a in ghost_motion};todo=deque()
        opposite={2:5,5:2,3:4,4:3}
        for q,direction in ghost_motion:
            for v,a in self.graph[q]:
                if a!=opposite.get(direction) and v not in gd:
                    gd[v]=2;todo.append(v)
        while todo:
            q=todo.popleft()
            for v,a in self.graph[q]:
                if v not in gd:
                    gd[v]=gd[q]+2;todo.append(v)
        bd=self.distances(blues) if blues else {}
        risk=self.forecast(normal_records,p,player_velocity) if normal_records else [{} for _ in range(7)]
        escape=gd.get(start,1000)<36
        best=None; escape_best=None; costs={start:0}; travel={start:0};first={}; parents={}; queue=[(0,start)]
        while queue:
            cost,q=heapq.heappop(queue)
            if cost!=costs[q]: continue
            if cost>350: break
            if q!=start and travel[q]>=12 and escape:
                score=cost-min(72,gd.get(q,200))*2
                if escape_best is None or score<escape_best[0]:escape_best=(score,q)
            if q!=start and q in food:
                score=cost- min(food[q],60)*0.12
                if best is None or score<best[0]: best=(score,q)
            if q!=start and q in bd and bd[q]==0 and (q not in whites or travel[q]<16):
                score=cost-180
                if best is None or score<best[0]: best=(score,q)
            for v,a in self.graph[q]:
                danger=gd.get(v,1000)-min(24,travel[q]*0.7)
                t=min(6,(travel[q]+5)//4)
                penalty= max(0,36-danger)**2/180+min(1.5,risk[t].get(v,0))*100
                nc=cost+2+penalty+min(1,self.visits.get(v,0)*0.1)
                if nc<costs.get(v,1e20):
                    costs[v]=nc;travel[v]=travel[q]+2; parents[v]=(q,a); first[v]=a if q==start else first[q]; heapq.heappush(queue,(nc,v))
        if escape_best is not None:best=escape_best
        if best is not None:
            action=first[best[1]]
            path=[]; q=best[1]
            while q!=start:
                q,a=parents[q]; path.append(a)
            path.reverse()
            if self.moving in (0,action):
                for i,a in enumerate(path[:4]):
                    if a!=action:
                        if {a,action} not in ({2,5},{3,4}):
                            action=a
                        break
        elif self.graph[start]:
            action=max(self.graph[start],key=lambda e:(gd.get(e[0],1000),-self.visits.get(e[0],0)))[1]
        else: action=self.action
        if self.stuck>3:
            options=self.graph[start]
            if options: action=options[(self.stuck//4)%len(options)][1]
        self.action=action
        self.note={'position':p,'node':start,'target':best,'ghost_distance':gd.get(start),'stuck':self.stuck}
        return action

    def explain(self):
        return self.note

def make_policy():
    return Policy()
