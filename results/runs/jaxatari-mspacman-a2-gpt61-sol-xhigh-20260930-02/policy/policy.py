"""Public-observation maze routing with ghost avoidance."""
import heapq
import math
from collections import deque


class Policy:
    NAV_STYLE = 0
    BUFFER_DISTANCE = 5
    LOOKAHEAD = 0
    RISK_RADIUS = 56
    HARD_DISTANCE = 14
    GHOST_WEIGHT = 300
    PILL_COST = 100
    SAFE_TIMER = 4
    EXIT_CAUTION = 1
    REVERSE_COST = 0
    ESCAPE = 1
    COMBO_WEIGHT = 0
    CHASE_KEEP = 0
    VETO_HORIZON = 12
    VETO_RADIUS = 9

    def __init__(self):
        self.reset()

    def reset(self):
        self.signature = None
        self.nodes = []
        self.graph = []
        self.lookup = {}
        self.powers = set()
        self.last_pos = None
        self.last_action = 4
        self.stuck = 0
        self.target = None
        self.visits = {}
        self.tick = 0
        self.prev_ghosts = []
        self.edible_until = 0
        self.prev_blue = False
        self.heading = 4
        self.fright_end = 0
        self.flash_seen = False
        self.last_edibles = 0
        self.combo = 0
        self.chase_point = None
        self.veto_prev = {}
        self.motion = {}

    def buffer_ok(self, delta, forward, backward):
        if abs(delta)>80: delta=-delta
        if self.NAV_STYLE==0: return abs(delta)<=self.BUFFER_DISTANCE
        return abs(delta)<=1 or abs(delta)<=self.BUFFER_DISTANCE and self.heading==(forward if delta>0 else backward)

    def build(self, walls):
        self.signature = tuple(walls)
        self.powers = set()
        self.visits = {}
        self.target = None
        def free(x,y):
            return not any(a-4 < x < a+w+4 and b-4 < y < b+h+4 for a,b,w,h in walls)
        self.nodes = [(x,y) for y in range(10,167,12) for x in range(2,160,4) if free(x,y)]
        self.lookup = {p:i for i,p in enumerate(self.nodes)}
        self.graph = [[] for _ in self.nodes]
        for i,(x,y) in enumerate(self.nodes):
            for dx,dy,a in [(4,0,3),(-4,0,4),(0,-12,2),(0,12,5)]:
                nx=(x+dx)%160
                ny=y+dy
                j=self.lookup.get((nx,ny))
                if j is not None and (dx and (abs(nx-x)>10 or free((x+nx)/2,y)) or dy and all(free(x,y+k*(1 if dy>0 else -1)) for k in range(1,12))):
                    self.graph[i].append((j,abs(dx)+abs(dy),a))
        self.motion={}
        for i,(x,y) in enumerate(self.nodes):
            for j,c,a in self.graph[i]:
                dx=1 if a==3 else -1 if a==4 else 0
                dy=1 if a==5 else -1 if a==2 else 0
                for k in range(c):
                    pos=((x+k*dx)%160,y+k*dy)
                    nxt=((x+(k+1)*dx)%160,y+(k+1)*dy)
                    self.motion.setdefault(pos,{})[a]=nxt

    def nearest(self,x,y):
        return min(range(len(self.nodes)),key=lambda i: min(abs(self.nodes[i][0]-x),160-abs(self.nodes[i][0]-x))+abs(self.nodes[i][1]-y))

    def distances(self, sources):
        dist=[9999.0]*len(self.nodes)
        q=[]
        for i,d in sources:
            if d<dist[i]:
                dist[i]=d
                heapq.heappush(q,(d,i))
        while q:
            d,i=heapq.heappop(q)
            if d!=dist[i]: continue
            for j,c,a in self.graph[i]:
                nd=d+c
                if nd<dist[j]:
                    dist[j]=nd
                    heapq.heappush(q,(nd,j))
        return dist

    def act(self, observation):
        action=self.plan(observation)
        if not self.VETO_HORIZON: return action
        objects=observation.get('objects',[])
        moving={}
        states=[]
        for z in objects:
            cat=z['category']
            if cat not in ('Blinky','Pinky','Inky','Sue'): continue
            p=(z['x']+5,z['y']+5)
            moving[cat]=p
            old=self.veto_prev.get(cat)
            direction=0
            if old:
                dx=p[0]-old[0]
                dy=p[1]-old[1]
                if abs(dx)>80: dx=-dx
                if dx and abs(dx)<8: direction=3 if dx>0 else 4
                elif dy and abs(dy)<8: direction=5 if dy>0 else 2
            if 68<p[0]<92 and 78<=p[1]<98: continue
            if self.last_pos and min(abs(p[0]-self.last_pos[0]),160-abs(p[0]-self.last_pos[0]))+abs(p[1]-self.last_pos[1])<75:
                states.append((p[0]%160,p[1],direction))
        self.veto_prev=moving
        if not states or not self.last_pos: return action
        x,y=self.last_pos
        if x<6 or x>154 or (x,y) not in self.motion: return action
        forecasts=[]
        current=set(states)
        opposite={2:5,5:2,3:4,4:3}
        for t in range(self.VETO_HORIZON):
            after=set()
            for gx,gy,h in current:
                if gx==80 and 58<gy<79:
                    after.add((80,gy-1,2))
                    continue
                options=self.motion.get((gx,gy),{})
                choices=[(a,p) for a,p in options.items() if a!=opposite.get(h)]
                if not choices: choices=list(options.items())
                if not choices: after.add((gx,gy,h))
                for a,(nx,ny) in choices: after.add((nx,ny,a))
            current=after
            forecasts.append([(gx,gy) for gx,gy,h in current])
        values={}
        for a in (2,3,4,5):
            px,py=x,y
            heading=self.heading
            minimum=9999
            for positions in forecasts:
                options=self.motion.get((px,py),{})
                if a in options: heading=a
                px,py=options.get(heading,(px,py))
                for gx,gy in positions:
                    dx=min(abs(px-gx),160-abs(px-gx))
                    dd=dx*dx+(py-gy)**2
                    minimum=min(minimum,dd)
            values[a]=minimum
        current_value=values.get(action,9999)
        if current_value<self.VETO_RADIUS**2:
            best=max(values,key=lambda a: values[a]+(1 if a==action else 0))
            if values[best]>current_value+4: return best
        return action

    def plan(self, observation):
        self.tick += 1
        objects=observation.get('objects',[])
        player=next((z for z in objects if z['category']=='Player'),None)
        if player is None: return 0
        walls=[(z['x'],z['y'],z['width'],z['height']) for z in objects if z['category']=='Wall']
        if walls and tuple(walls)!=self.signature: self.build(walls)
        if not self.nodes: return 4
        x,y=player['x']+5,player['y']+5
        pos=(x,y)
        self.stuck=self.stuck+1 if self.last_pos==pos else 0
        if self.last_pos is not None:
            vx=x-self.last_pos[0]
            vy=y-self.last_pos[1]
            if abs(vx)>80: vx=-vx
            if vx and abs(vx)<10: self.heading=3 if vx>0 else 4
            elif vy and abs(vy)<10: self.heading=5 if vy>0 else 2
        self.last_pos=pos
        start=self.nearest(x,y)
        sx,sy=self.nodes[start]
        self.visits[start]=self.visits.get(start,0)+1
        pellets=set()
        fruits=[]
        ghosts=[]
        blue=[]
        saw_white=False
        for z in objects:
            cat=z['category']
            if cat=='Pellet':
                i=self.lookup.get((z['x']+2,z['y']+1))
                if i is not None: pellets.add(i)
            elif cat=='PowerPellet':
                i=self.nearest(z['x']+2,z['y']+3.5)
                self.powers.add(i)
            elif cat in ('Blinky','Pinky','Inky','Sue','WhiteGhost','BlueGhost'):
                gx,gy=z['x']+5,z['y']+5
                i=self.nearest(gx,gy)
                # The reincarnation chamber is disconnected from normal routes.
                if 68<gx<92 and 68<gy<97:
                    if self.EXIT_CAUTION and cat in ('Blinky','Pinky','Inky','Sue') and gy<78:
                        ghosts.append((self.nearest(80,58),gy-58))
                    continue
                if cat in ('BlueGhost','WhiteGhost'): blue.append(i)
                else: ghosts.append((i,0))
                saw_white=saw_white or cat=='WhiteGhost'
            elif cat in ('Cherry','Strawberry','Orange','Pretzel','Apple','Pear','Banana'):
                fruits.append(self.nearest(z['x']+z['width']/2,z['y']+z['height']/2))
        eaten=[i for i in self.powers if abs(self.nodes[i][0]-x)+abs(self.nodes[i][1]-y)<=5]
        if eaten:
            self.fright_end=self.tick+85
            self.flash_seen=False
            self.combo=0
        if blue and self.last_edibles==0 and self.fright_end<self.tick:
            self.fright_end=self.tick+85
            self.flash_seen=False
        if saw_white and not self.flash_seen:
            self.fright_end=self.tick+20
            self.flash_seen=True
        if len(blue)<self.last_edibles and blue: self.combo+=self.last_edibles-len(blue)
        self.last_edibles=len(blue)
        self.powers.difference_update(eaten)
        if self.SAFE_TIMER and self.fright_end-self.tick<=self.SAFE_TIMER:
            ghosts.extend((i,0) for i in blue)
            blue=[]
        danger=self.distances(ghosts)
        player_dist=self.distances([(start,0)])
        projected=[d-min(self.LOOKAHEAD,player_dist[i]) for i,d in enumerate(danger)]
        # Route costs account for enemies in the next several movement decisions.
        costs=[1+max(0,self.RISK_RADIUS-d)**2/40+(1000 if d<self.HARD_DISTANCE else 0) for d in projected]
        if blue and danger[start]>40:
            for i in self.powers: costs[i]+=self.PILL_COST
        dist=[99999.0]*len(self.nodes)
        first=[None]*len(self.nodes)
        previous=[None]*len(self.nodes)
        dist[start]=0
        q=[(0,start)]
        while q:
            d,i=heapq.heappop(q)
            if d!=dist[i]: continue
            for j,c,a in self.graph[i]:
                nd=d+c*(costs[i]+costs[j])/2
                if i==start and a=={2:5,5:2,3:4,4:3}.get(self.heading): nd+=self.REVERSE_COST
                if nd<dist[j]:
                    dist[j]=nd
                    first[j]=j if i==start else first[i]
                    previous[j]=i
                    heapq.heappush(q,(nd,j))
        targets=[]
        for i in pellets:
            if i!=start: targets.append((dist[i]/10+(max(0,45-danger[i]))*0.8,i))
        near=danger[start]
        for i in self.powers:
            if i!=start: targets.append((dist[i]/(100 if near<85 else 12),i))
        for i in fruits:
            if i!=start: targets.append((dist[i]/60,i))
        for i in blue:
            if i!=start and (not self.SAFE_TIMER or player_dist[i]<max(0,self.fright_end-self.tick-self.SAFE_TIMER)*3):
                weight=self.GHOST_WEIGHT*(2**min(3,self.combo) if self.COMBO_WEIGHT else 1)
                if self.CHASE_KEEP and self.chase_point is not None and abs(self.nodes[i][0]-self.chase_point[0])+abs(self.nodes[i][1]-self.chase_point[1])<12: weight*=1.5
                targets.append((dist[i]/weight,i))
        if targets:
            _,goal=min(targets)
            if self.ESCAPE and min(targets)[0]>100 and near<65:
                escape=[i for i in range(len(self.nodes)) if 24<=abs(self.nodes[i][0]-x)+abs(self.nodes[i][1]-y)<=64 and danger[i]>near+10 and dist[i]<1500]
                if escape:
                    goal=min(escape,key=lambda i: dist[i]/10+self.visits.get(i,0)*0.5)
            nxt=first[goal]
            self.target=self.nodes[goal]
            self.chase_point=self.target if goal in blue else None
            path=[]
            p=goal
            while p is not None and p!=start:
                path.append(p)
                p=previous[p]
            path.reverse()
            if len(path)>1:
              for k in range(min(len(path)-1,5 if self.NAV_STYLE==2 else 1)):
                ax,ay=self.nodes[path[k]]
                bx,by=self.nodes[path[k+1]]
                # Buffer a perpendicular turn before crossing a junction.
                if ay==sy and by!=ay and self.buffer_ok(ax-x,3,4):
                    self.last_action=5 if by>ay else 2
                    return self.last_action
                if ax==sx and bx!=ax and self.buffer_ok(ay-y,5,2):
                    self.last_action=3 if bx>ax else 4
                    return self.last_action
                if ay!=sy and ax!=sx: break
        else:
            nxt=max((j for j,c,a in self.graph[start]),key=lambda j: danger[j]-self.visits.get(j,0)*0.1,default=None)
        if nxt is None: return self.last_action
        nx,ny=self.nodes[nxt]
        if ny!=sy:
            # Align with the corridor before issuing a turn.
            if not self.buffer_ok(sx-x,3,4):
                action=3 if sx>x else 4
            else: action=5 if ny>y else 2
        elif not self.buffer_ok(sy-y,5,2):
            action=5 if sy>y else 2
        else:
            dx=nx-x
            if abs(dx)>80: dx=-dx
            action=3 if dx>0 else 4
        if self.stuck>5:
            choices=self.graph[start]
            if choices:
                j,c,action=max(choices,key=lambda t: danger[t[0]]-self.visits.get(t[0],0)*2-(20 if t[2]==self.last_action else 0))
        self.last_action=action
        return action
