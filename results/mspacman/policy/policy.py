"""Observation-only maze navigation baseline."""
import heapq
import math
from collections import deque

DIRS = ((2, 0, 3), (-2, 0, 4), (0, -2, 2), (0, 2, 5))
FRUITS = {'Cherry': 100, 'Strawberry': 200, 'Orange': 500,
          'Pretzel': 700, 'Apple': 1000, 'Pear': 2000, 'Banana': 5000}
HOSTILE = {'Blinky', 'Pinky', 'Inky', 'Sue'}


class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.wall_key = None
        self.nodes = []
        self.index = {}
        self.adj = []
        self.last_pos = None
        self.velocity_action = 3
        self.last_action = 3
        self.stuck = 0
        self.visits = {}
        self.powers = {}
        self.step = 0
        self.info = {}

    def build(self, walls):
        key = tuple(sorted((o['x'], o['y'], o['width'], o['height']) for o in walls))
        if key == self.wall_key:
            return
        self.wall_key = key
        self.nodes = []
        self.index = {}
        self.visits = {}
        self.powers = {}
        for y in range(6, 172, 2):
            for x in range(0, 160, 2):
                if any(x+5 > wx and x-5 < wx+w and y+5 > wy and y-5 < wy+h
                       for wx, wy, w, h in key):
                    continue
                self.index[x, y] = len(self.nodes)
                self.nodes.append((x, y))
        self.adj = [[] for _ in self.nodes]
        for i, (x, y) in enumerate(self.nodes):
            for dx, dy, a in DIRS:
                q = ((x+dx) % 160, y+dy)
                if q in self.index:
                    self.adj[i].append((self.index[q], a))

    def nearest(self, x, y):
        q = (int(round(x/2))*2, int(round(y/2))*2)
        if q in self.index:
            return self.index[q]
        return min(range(len(self.nodes)), key=lambda i: abs(self.nodes[i][0]-x)+abs(self.nodes[i][1]-y))

    def distances(self, sources):
        dist = [10000]*len(self.nodes)
        queue = deque()
        for i in sources:
            dist[i] = 0
            queue.append(i)
        while queue:
            i = queue.popleft()
            d = dist[i]+2
            for j, a in self.adj[i]:
                if d < dist[j]:
                    dist[j] = d
                    queue.append(j)
        return dist

    def act(self, observation):
        self.step += 1
        obs = observation['objects']
        walls = [o for o in obs if o['category'] == 'Wall']
        self.build(walls)
        player = next((o for o in obs if o['category'] == 'Player'), None)
        if not player or not self.nodes:
            return self.last_action
        pos = (player['x']+5, player['y']+5)
        if self.last_pos is not None:
            dx,dy=pos[0]-self.last_pos[0],pos[1]-self.last_pos[1]
            if abs(dx)>80: dx=-dx
            if dx and abs(dx)>=abs(dy): self.velocity_action=3 if dx>0 else 4
            elif dy: self.velocity_action=5 if dy>0 else 2
        self.stuck = self.stuck+1 if pos == self.last_pos else 0
        self.last_pos = pos
        start = self.nearest(*pos)
        self.visits[start] = self.visits.get(start, 0)+1
        emerging=[]
        enemies = []
        blues = []
        goals = {}
        for o in obs:
            c = o['category']
            if c == 'PowerPellet':
                self.powers[(o['x']+2, o['y']+4)] = self.step
            if c in HOSTILE:
                # Ghosts in the chamber cannot yet collide on the outside.
                if not (68 < o['x']+5 < 92 and 68 < o['y']+5 < 92):
                    enemies.append(self.nearest(o['x']+5, o['y']+5))
                elif o['y']+5<78:
                    emerging.append(o['y']+5-58)
            elif c == 'BlueGhost':
                blues.append(self.nearest(o['x']+5, o['y']+5))
            elif c == 'Pellet':
                q = (o['x']+2, o['y']+1)
                if q in self.index:
                    goals[self.index[q]] = 10
            elif c in FRUITS:
                goals[self.nearest(o['x']+o['width']/2, o['y']+o['height']/2)] = FRUITS[c]/3
        for q, seen in list(self.powers.items()):
            if abs(q[0]-pos[0])+abs(q[1]-pos[1]) < 7 and self.step-seen>1:
                del self.powers[q]
            elif q in self.index:
                goals[self.index[q]] = 25 if enemies else 12
        for g in blues:
            goals[g] = 150
        danger = self.distances(enemies)
        if emerging:
            arrival=self.distances([self.nearest(80,58)])
            delay=max(0,min(emerging))
            danger=[min(d,a+delay) for d,a in zip(danger,arrival)]
        if danger[start]<48:
            for q in self.powers:
                if q in self.index: goals[self.index[q]]=100
        dist = [math.inf]*len(self.nodes)
        first = [0]*len(self.nodes)
        travel = [0]*len(self.nodes)
        parent = [-1]*len(self.nodes)
        dist[start] = 0
        queue = [(0, start)]
        best = None
        best_value = -math.inf
        max_goal=max(goals.values(),default=10)
        while queue:
            d, i = heapq.heappop(queue)
            if d != dist[i]:
                continue
            if best is not None and max_goal/(d+8)<best_value:
                break
            if i in goals and i != start:
                value = goals[i]/(d+8)
                if value > best_value:
                    best_value, best = value, i
            for j, action in self.adj[i]:
                penalty = max(0, 22+min(40,travel[i]+2)-danger[j])**2/25
                cost = 2+penalty
                if i == start and action != self.last_action:
                    cost += 1
                nd = d+cost
                if nd < dist[j]:
                    dist[j] = nd
                    first[j] = action if i == start else first[i]
                    parent[j] = i
                    travel[j] = travel[i]+2
                    heapq.heappush(queue, (nd, j))
        action = first[best] if best is not None else self.last_action
        # Native movement persists when a perpendicular command is blocked.
        # Buffer the next turn before crossing its center during frame skip.
        if best is not None and action == self.velocity_action:
            path=[]
            cur=best
            while cur != start and cur>=0:
                path.append(cur)
                cur=parent[cur]
            path.reverse()
            for k in range(1,min(len(path),4)):
                x0,y0=self.nodes[path[k-1]]
                x1,y1=self.nodes[path[k]]
                ddx=x1-x0
                if abs(ddx)>80: ddx=-ddx
                nxt=3 if ddx>0 else 4 if ddx<0 else 5 if y1>y0 else 2
                if nxt != action:
                    if k*2 <= 4:
                        action=nxt
                    break
        if self.stuck > 3:
            choices = self.adj[start]
            if choices:
                j, action = max(choices, key=lambda t: danger[t[0]]-self.visits.get(t[0], 0))
        self.last_action = action
        self.info = {'position':pos,'target':self.nodes[best] if best is not None else None,
                     'danger':danger[start], 'stuck':self.stuck, 'action':action}
        return action

    def explain(self):
        return self.info


def make_policy():
    return Policy()
