from collections import defaultdict
import heapq

MOVES = ((2, 0, -1), (3, 1, 0), (4, -1, 0), (5, 0, 1))

class Policy:
    def reset(self):
        self.walls = None
        self.nodes = set()
        self.graph = {}
        self.remaining = set()
        self.missing = defaultdict(int)
        self.target = None
        self.last_score = None
        self.last_pos = None
        self.last_action = 3
        self.prev_ghosts = {}

    def _map(self, observation):
        walls = tuple(sorted((o['x'], o['y'], o['width'], o['height'])
                             for o in observation['objects'] if o['category'] == 'Wall'))
        food = {(o['x'] + o['width']//2, o['y'] + o['height']//2)
                for o in observation['objects'] if o['category'] in ('Pellet', 'PowerPellet')}
        player = next((o for o in observation['objects'] if o['category'] == 'Player'), None)
        pos = (player['x'] + player['width']//2, player['y'] + player['height']//2) if player else None
        if walls != self.walls or not self.graph:
            self.walls = walls
            self.wall_rows = [dict(x=x, y=y, width=w, height=h) for x,y,w,h in walls]
            candidates = set(food)
            if pos is not None:
                candidates.add(pos)
            self.nodes = {p for p in candidates if self._clear(p,p)}
            self.graph = {p: [] for p in self.nodes}
            for x,y in self.nodes:
                neighbors = [(x+8,y),(x-8,y),(x,y+12),(x,y-12)]
                if y == 106 and x == 80:
                    neighbors.extend(((74,106),(86,106)))
                if y == 106 and x in (74,86):
                    neighbors.append((80,106))
                for q in neighbors:
                    if q in self.nodes and self._clear((x,y),q):
                        self.graph[(x,y)].append(q)
            self.remaining = food.intersection(self.nodes)
            self.missing = defaultdict(int)
            self.target = None
        active = food.intersection(self.nodes)
        for p in list(self.remaining):
            if p in active:
                self.missing[p] = 0
            else:
                self.missing[p] += 1
                if self.missing[p] >= 2:
                    self.remaining.discard(p)
                    if self.target == p:
                        self.target = None
        self.remaining.update(active)
        for p in active:
            self.missing[p] = 0
        return player, active

    def _clear(self, a, b):
        x1,y1=a; x2,y2=b
        for w in getattr(self, 'wall_rows', ()):
            if x1 == x2:
                if w['x'] < x1+5 and w['x']+w['width'] > x1-5 and max(y1,y2)+5 > w['y'] and min(y1,y2)-5 < w['y']+w['height']:
                    return False
            elif y1 == y2:
                if w['y'] < y1+5 and w['y']+w['height'] > y1-5 and max(x1,x2)+5 > w['x'] and min(x1,x2)-5 < w['x']+w['width']:
                    return False
        return True

    def _dijkstra(self, source):
        dist = {source: 0}
        prev = {}
        queue = [(0, source)]
        while queue:
            cost, p = heapq.heappop(queue)
            if cost != dist[p]:
                continue
            for q in self.graph.get(p, ()):
                nd = cost + abs(q[0]-p[0]) + abs(q[1]-p[1])
                if nd < dist.get(q, 10**9):
                    dist[q] = nd
                    prev[q] = p
                    heapq.heappush(queue, (nd,q))
        return dist, prev

    def _move(self, pos, dx, dy):
        for n in (4,3,2,1):
            q=(pos[0]+dx*n,pos[1]+dy*n)
            if self._clear(pos,q):
                return q
        return pos

    def _ghost_escape(self, action, pos, observation):
        ghosts=[]
        current={}
        for obj in observation['objects']:
            cat=obj['category']
            if cat in ('Blinky','Pinky','Inky','Sue','BlueGhost','WhiteGhost'):
                gp=(obj['x']+obj['width']//2,obj['y']+obj['height']//2)
                current[cat]=gp
                if cat != 'BlueGhost':
                    old=self.prev_ghosts.get(cat)
                    if old is not None:
                        vx=max(-4,min(4,gp[0]-old[0])); vy=max(-4,min(4,gp[1]-old[1]))
                        if abs(gp[0]-old[0])+abs(gp[1]-old[1]) > 8:
                            vx=vy=0
                    else:
                        vx=vy=0
                    ghosts.append((gp[0],gp[1],vx,vy))
        nearby=min((max(abs(pos[0]-g[0]),abs(pos[1]-g[1])) for g in ghosts),default=999)
        self.prev_ghosts=current
        if nearby > 28 or not ghosts:
            return action
        by_id={a:(dx,dy) for a,dx,dy in MOVES}
        def risk(a):
            dx,dy=by_id[a]
            pp=pos
            total=0
            for t in (1,2,3):
                pp=self._move(pp,dx,dy)
                for gx,gy,vx,vy in ghosts:
                    gap=max(abs(pp[0]-(gx+vx*t)),abs(pp[1]-(gy+vy*t)))
                    if gap < 19:
                        total+=(19-gap)**2
                    if gap < 11:
                        total+=150
            return total
        original=risk(action)
        if original == 0:
            return action
        scores={a:risk(a)+(0 if a==action else 5) for a,_,_ in MOVES}
        best=min(scores,key=scores.get)
        return best if scores[best] < original else action

    def act(self, observation):
        player, active = self._map(observation)
        if not player or not self.nodes:
            return 3
        pos = (player['x'] + player['width']//2, player['y'] + player['height']//2)
        score_obj = next((o for o in observation['objects'] if o['category'] == 'PlayerScore'), None)
        score = score_obj['value'] if score_obj else 0
        if self.last_score is not None and score > self.last_score:
            near = [p for p in self.remaining if abs(p[0]-pos[0])+abs(p[1]-pos[1]) <= 8]
            if near:
                nearest = min(near, key=lambda p: abs(p[0]-pos[0])+abs(p[1]-pos[1]))
                self.remaining.discard(nearest)
                if self.target == nearest:
                    self.target = None
        self.last_score = score
        source = min(self.nodes, key=lambda p: abs(p[0]-pos[0])+abs(p[1]-pos[1]))
        dist, prev = self._dijkstra(source)
        if self.target not in self.remaining or self.target not in dist:
            choices = [p for p in self.remaining if p in dist]
            if not choices:
                self.target = None
                return self.last_action
            self.target = min(choices, key=lambda p: (dist[p], p[1], p[0]))
        target = self.target
        if target == source:
            self.target = None
            action = self.last_action
        else:
            path = [target]
            while path[-1] != source and path[-1] in prev:
                path.append(prev[path[-1]])
            if path[-1] != source or len(path) < 2:
                self.target = None
                action = self.last_action
            else:
                waypoint = path[-2]
                dx,dy=waypoint[0]-pos[0],waypoint[1]-pos[1]
                if abs(dx) >= abs(dy) and dx:
                    action = 3 if dx > 0 else 4
                elif dy:
                    action = 5 if dy > 0 else 2
                else:
                    action = 3 if waypoint[0] > pos[0] else 4 if waypoint[0] < pos[0] else 5 if waypoint[1] > pos[1] else 2
        action=self._ghost_escape(action,pos,observation)
        self.last_action=action
        self.last_pos=pos
        return action
