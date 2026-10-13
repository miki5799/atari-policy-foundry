import heapq
from collections import deque


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.signature = None
        self.graph = {}
        self.powers = set()
        self.previous = None
        self.action = 3
        self.visits = {}
        self.tick = 0
        self.stuck = 0

    def build(self, walls):
        self.graph = {}
        for y in range(6, 171, 2):
            for x in range(0, 160, 2):
                if any(x > a-6 and x < a+w+6 and y > b-6 and y < b+h+6
                       for a,b,w,h in walls):
                    continue
                self.graph[x,y] = []
        for x,y in self.graph:
            for dx,dy,a in ((0,-2,2),(2,0,3),(-2,0,4),(0,2,5)):
                n=((x+dx)%160,y+dy)
                if n in self.graph:
                    self.graph[x,y].append((n,a))
        self.nodes = list(self.graph)
        self.powers.clear()
        self.visits.clear()

    def nearest(self, p):
        x,y=p
        q=(int(round(x/2)*2)%160,int(round(y/2)*2))
        if q in self.graph:
            return q
        return min(self.nodes,key=lambda n: min(abs(x-n[0]),160-abs(x-n[0]))**2+(y-n[1])**2)

    def act(self, observation):
        self.tick += 1
        objects=observation.get('objects',[])
        walls=tuple((o['x'],o['y'],o['width'],o['height']) for o in objects if o['category']=='Wall')
        if walls and walls != self.signature:
            self.signature=walls
            self.build(walls)
        player=next((o for o in objects if o['category']=='Player'),None)
        if not player or not self.graph:
            return 3
        pos=(player['x']+5,player['y']+5)
        start=self.nearest(pos)
        self.stuck=self.stuck+1 if pos==self.previous else 0
        self.previous=pos
        self.visits[start]=self.visits.get(start,0)+1
        pellets=set()
        ghosts=[]
        blue=[]
        fruits=[]
        for o in objects:
            c=o['category']
            p=(o['x']+o['width']/2,o['y']+o['height']/2)
            if c=='Pellet':
                n=(o['x']+2,o['y']+1)
                if n in self.graph: pellets.add(n)
            elif c=='PowerPellet':
                n=self.nearest(p)
                self.powers.add(n)
            elif c in ('Blinky','Pinky','Inky','Sue'):
                ghosts.append(self.nearest(p))
            elif c in ('BlueGhost','WhiteGhost'):
                blue.append(self.nearest(p))
            elif c in ('Cherry','Strawberry','Orange','Pretzel','Apple','Pear','Banana') and not o.get('hud'):
                fruits.append(self.nearest(p))
        self.powers={n for n in self.powers if abs(n[0]-pos[0])+abs(n[1]-pos[1])>5}
        gd={}
        queue=deque()
        for g in ghosts:
            gd[g]=0; queue.append(g)
        while queue:
            n=queue.popleft()
            d=gd[n]+2
            for q,a in self.graph[n]:
                if q not in gd:
                    gd[q]=d; queue.append(q)
        targets={n:10 for n in pellets}
        for n in self.powers: targets[n]=25
        for n in fruits: targets[n]=30
        for n in blue: targets[n]=150
        dist={start:0}
        first={}
        parent={}
        h=[(0,start)]
        best=None; bestval=-1e20
        while h:
            cost,n=heapq.heappop(h)
            if cost!=dist[n]:continue
            if n!=start and n in targets:
                val=targets[n]/(cost+12)
                if val>bestval:
                    bestval=val;best=n
            for q,a in self.graph[n]:
                danger=gd.get(q,1000)
                risk=0 if q in self.powers else max(0,25-danger)*2
                nc=cost+2+risk
                if nc<dist.get(q,1e30):
                    dist[q]=nc
                    first[q]=a if n==start else first[n]
                    parent[q]=(n,a)
                    heapq.heappush(h,(nc,q))
        action=first.get(best,self.action)
        if best is not None:
            path=[]; n=best
            while n!=start:
                prev,a=parent[n]; path.append((n,a)); n=prev
            path.reverse()
            for i,(n,a) in enumerate(path[:4]):
                if a!=action:
                    action=a
                    break
        if self.stuck>4:
            options=self.graph[start]
            if options:
                action=min(options,key=lambda z:self.visits.get(z[0],0)+max(0,25-gd.get(z[0],1000))*10)[1]
        self.action=action
        return action
