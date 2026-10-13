from collections import deque

DIRS=((2,0,-1),(3,1,0),(4,-1,0),(5,0,1))

class Policy:
    def __init__(self):
        self.reset()
    def reset(self):
        self.wall_key=None
        self.free=None
        self.neigh=None
        self.visits={}
        self.last_pos=None
        self.last_action=3
        self.stuck=0
        self.target=None
        self.bad_targets={}
        self.last_score=None
        self.no_reward=0
        self.prev_ghost_pos={}
        self.ghost_tracks=[]
        self.prev_player=None
        self.move_dir=(0,0)
    def _build(self,walls):
        self.wall_key=walls
        width=151; height=163; n=width*height
        free=bytearray(n)
        for y in range(height):
            for x in range(width):
                if x<2 or y<4 or x>148 or y>162: continue
                blocked=False
                for wx,wy,ww,wh in walls:
                    if x<wx+ww and x+10>=wx and y<=wy+wh and y+10>=wy:
                        blocked=True; break
                if not blocked: free[y*width+x]=1
        self.free=free
        self.neigh=[None]*n
        for y in range(1,height-1):
            for x in range(1,width-1):
                i=y*width+x
                if not free[i]: continue
                self.neigh[i]=tuple((a,j) for a,j in ((2,i-width),(3,i+1),(4,i-1),(5,i+width)) if free[j])
    def act(self,observation):
        objs=observation['objects']
        player=next((o for o in objs if o['category']=='Player'),None)
        if player is None:return 0
        x=player['x'];y=player['y']
        if self.prev_player is not None:
            mx=x-self.prev_player[0];my=y-self.prev_player[1]
            if 0<abs(mx)+abs(my)<=4:
                self.move_dir=(1 if mx>0 else -1 if mx<0 else 0,0) if abs(mx)>=abs(my) else (0,1 if my>0 else -1)
        self.prev_player=(x,y)
        now={o['category']:(o['x'],o['y']) for o in objs if o['category'] in ('Blinky','Pinky','Inky','Sue')}
        self.ghost_tracks=[]
        for k,(gx,gy) in now.items():
            px,py=self.prev_ghost_pos.get(k,(gx,gy))
            vx=gx-px;vy=gy-py
            if abs(vx)+abs(vy)>5:vx=vy=0
            self.ghost_tracks.append((gx,gy,vx,vy))
        self.prev_ghost_pos=now
        for o in objs:
            if o['category']=='WhiteGhost':self.ghost_tracks.append((o['x'],o['y'],0,0))
        walls=tuple((o['x'],o['y'],o['width'],o['height']) for o in objs if o['category']=='Wall')
        if walls!=self.wall_key:self._build(walls); self.visits={}; self.target=None; self.bad_targets={}
        self.visits[(x,y)]=self.visits.get((x,y),0)+1
        if self.last_pos==(x,y):self.stuck+=1
        else:self.stuck=0
        self.last_pos=(x,y)
        score=next((o["value"] for o in objs if o["category"]=="PlayerScore"),0)
        self.no_reward = self.no_reward+1 if score==self.last_score else 0
        self.last_score=score
        if self.no_reward>24 and self.target is not None:
            self.bad_targets[self.target]=observation["episode_step"]+80
            self.target=None; self.no_reward=0
        width=151
        start=y*width+x if 0<=x<width and 0<=y<163 else -1
        if start<0 or not self.free[start]:
            return self._shield(x,y,self._fallback(objs,x,y))
        targets={}
        for o in objs:
            if o['category'] in ('Pellet','PowerPellet','Cherry','Strawberry','Orange','Pretzel','Apple','Pear','Banana','BlueGhost'):
                tx=o['x']-(0 if o['category']=='BlueGhost' else 3);ty=o['y']-(0 if o['category']=='BlueGhost' else 4)
                if 0<=tx<width and 0<=ty<163:
                    i=ty*width+tx
                    if self.free[i] and self.bad_targets.get(i,0)<observation['episode_step']:targets[i]=o['category']
        if not targets:return self._shield(x,y,self._fallback(objs,x,y))
        ghosts=[]
        for o in objs:
            if o['category'] in ('Blinky','Pinky','Inky','Sue','WhiteGhost'):
                ghosts.append((o['x'],o['y']))
        danger=bytearray(len(self.free))
        for gx,gy in ghosts:
            for yy in range(max(0,gy-15),min(163,gy+16)):
                for xx in range(max(0,gx-15),min(width,gx+16)):
                    if abs(xx-gx)+abs(yy-gy)<21:danger[yy*width+xx]=1
        seen=bytearray(len(self.free));seen[start]=1
        q=deque([(start,0,0,0,0)])
        best=None;best_val=-1e9;best_d=0
        while q:
            i,d,first,first_len,turn=q.popleft()
            if i in targets:
                kind=targets[i]
                val=(120 if kind=='BlueGhost' and d<100 else 20 if kind=='PowerPellet' else 40 if kind not in ('Pellet','PowerPellet','BlueGhost') else 0)-d+(30 if i==self.target else 0)
                if val>best_val:best_val=val;best=first;best_d=d;best_target=i;best_turn=turn;best_first_len=first_len
                if d>best_d+80:break
            if d>180:break
            for a,j in (self.neigh[i] or ()):
                if not seen[j] and (not danger[j] or j==start):
                    seen[j]=1
                    nf=first or a
                    nt=turn or (a if first and a!=first else 0)
                    nl=first_len+1 if (not turn and (not first or a==first)) else first_len
                    q.append((j,d+1,nf,nl,nt))
        if best is None:
            return self._shield(x,y,self._fallback(objs,x,y))
        if best==0:
            return self._shield(x,y,self._fallback(objs,x,y))
        if best_turn and best_first_len<=8:
            best=best_turn
        self.last_action=best
        self.target=best_target
        return self._shield(x,y,best)
    def _project(self,x,y,dx,dy):
        mx,my=self.move_dir
        for _ in range(4):
            tx=x+dx;ty=y+dy
            if 0<=tx<151 and 0<=ty<163 and self.free[ty*151+tx]:
                x,y=tx,ty
            else:
                tx=x+mx;ty=y+my
                if 0<=tx<151 and 0<=ty<163 and self.free[ty*151+tx]:x,y=tx,ty
        return x,y
    def _shield(self,x,y,action):
        if not self.ghost_tracks:return action
        options=[]
        for a,dx,dy in DIRS:
            nx,ny=self._project(x,y,dx,dy)
            if (nx,ny)==(x,y):continue
            d1=min(abs(nx-gx-vx)+abs(ny-gy-vy) for gx,gy,vx,vy in self.ghost_tracks)
            nnx,nny=self._project(nx,ny,dx,dy)
            d2=min(abs(nnx-gx-2*vx)+abs(nny-gy-2*vy) for gx,gy,vx,vy in self.ghost_tracks)
            options.append((min(d1,d2),a))
        if not options:return action
        base=next((risk for risk,a in options if a==action),None)
        if base is None or base>=8:return action
        safest,choice=max(options)
        return choice if safest>=base+6 else action
    def _fallback(self,objs,x,y):
        picks=[]
        for a,dx,dy in DIRS:
            nx=x+dx*4;ny=y+dy*4
            if 0<=nx<151 and 0<=ny<163 and self.free[ny*151+nx]:
                score=-self.visits.get((nx,ny),0)*20
                ghosts=[(o['x'],o['y']) for o in objs if o['category'] in ('Blinky','Pinky','Inky','Sue','WhiteGhost')]
                if ghosts and min(abs(x-gx)+abs(y-gy) for gx,gy in ghosts)<50:
                    score+=5*min(abs(nx-gx)+abs(ny-gy) for gx,gy in ghosts)
                    whites=[(o['x'],o['y']) for o in objs if o['category']=='WhiteGhost']
                    if whites and min(abs(x-gx)+abs(y-gy) for gx,gy in whites)<24:
                        score=100*min(abs(nx-gx)+abs(ny-gy) for gx,gy in ghosts)-min(self.visits.get((nx,ny),0),10)*2
                if a==self.last_action:score+=3
                score+=((x*13+y*7+a*11)%17)*0.01
                picks.append((score,a))
        if picks:
            a=max(picks)[1];self.last_action=a;return a
        return self.last_action

def make_policy():
    return Policy()
