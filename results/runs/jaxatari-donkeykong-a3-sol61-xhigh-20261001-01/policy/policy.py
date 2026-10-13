class Policy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.floor = 0
        self.mode = 'walk'
        self.last_y = None
        self.still = 0
        self.climb_time = 0
        self.climb_y = None
        self.screen = None
        self.start_wait = 0
        self.jump_until = 0
        self.lives = None
        self.pause = 0
        self.previous_barrels = []
        self.previous_fireballs = {}
        self.rivet_phase = 'left'
        self.excursion = False
        self.rivet_round = 0
        self.back_goal = 155
        self.back_drop = 0

    def act(self, observation):
        objects = observation['objects']
        p = next((v for v in objects if v['category'] == 'Player'), None)
        if p is None:
            return 1
        lives = next((v['value'] for v in objects if v['category'] == 'Lives'), self.lives)
        if self.lives is not None and lives < self.lives:
            self.floor = 0
            self.mode = 'walk'
            self.climb_time = 0
            self.last_y = None
            self.pause = 0
            self.start_wait = 9
            self.rivet_phase = 'left'
            self.excursion = False
            self.lives = lives
            return 1
        self.lives = lives
        if any(v['category'] == 'PlayerScore' for v in objects):
            self.floor = 0
            self.mode = 'walk'
            self.climb_time = 0
            self.last_y = None
            self.start_wait = 9
            self.pause = 0
            self.rivet_phase = 'left'
            self.excursion = False
            return 1
        if self.start_wait:
            self.start_wait -= 1
            return 0
        rivets = [v for v in objects if v['category'] == 'Rivet']
        kind = 'rivets' if rivets or any(v['category']=='Fireball' for v in objects) else 'barrels'
        if kind != self.screen:
            self.screen = kind
            if kind == 'rivets':
                self.rivet_round += 1
            self.floor = 0
            self.mode = 'walk'
            self.climb_time = 0
            self.rivet_phase = 'left'
            self.excursion = False
        x, y = p['x'], p['y']
        barrels = [v for v in objects if v['category'] == 'Barrel']
        moving = []
        for b in barrels:
            nearest = min(self.previous_barrels, key=lambda z: (z['x']-b['x'])**2+(z['y']-b['y'])**2, default=None)
            vx = b['x']-nearest['x'] if nearest and abs(b['x']-nearest['x'])<5 and abs(b['y']-nearest['y'])<6 else 0
            vy = b['y']-nearest['y'] if nearest and abs(b['x']-nearest['x'])<5 and abs(b['y']-nearest['y'])<6 else 0
            moving.append((b, vx, vy))
        self.previous_barrels = barrels
        balls = [v for v in objects if v['category']=='Fireball']
        ball_moves = [(b, max(-2,min(2,b['x']-self.previous_fireballs.get(b['y'],b['x'])))) for b in balls]
        self.previous_fireballs = {b['y']:b['x'] for b in balls}
        if self.mode == 'back':
            self.still = self.still + 1 if y == self.last_y else 0
            self.last_y = y
            if y >= self.back_goal-1 and self.still >= 3:
                self.floor += self.back_drop
                self.mode = 'walk'
                return 4 if self.rivet_phase == 'right' else 3
            if self.still >= 3:
                target = 116 if self.rivet_phase=='right' else 40
                self.still = 0
                return 3 if x < target else 4
            return 5
        if self.mode == 'down':
            self.still = self.still + 1 if y == self.last_y else 0
            self.last_y = y
            if y >= 155 and self.still >= 3:
                self.floor = 0
                self.mode = 'walk'
                self.rivet_phase = 'right'
            else:
                if self.still >= 3:
                    down_target = 40 if round((155-y)/28)%2 else 39
                    if x < down_target:
                        return 3
                    if x > down_target:
                        return 4
                return 5
        if self.mode == 'climb':
            if kind == 'rivets' and self.rivet_round > 1:
                ground_y=155-28*self.floor
                dangerous=any(abs(b['y']-(ground_y-19))<3 and abs(b['x']-x)<34
                              and vx*(x-b['x'])>0 for b,vx in ball_moves)
                at_final_roof = self.floor==3 and len(rivets)==1 and y <= ground_y-26
                if dangerous and y < ground_y-4 and not at_final_roof:
                    self.mode = 'back'
                    self.back_goal = ground_y
                    self.back_drop = 0
                    self.last_y = y
                    self.still = 0
                    return 5
            self.climb_time += 1
            self.still = self.still + 1 if y == self.last_y else 0
            self.last_y = y
            next_ground = (155-28*(self.floor+1)) if kind=='rivets' else [176,145+x/12,130-x/12,89+x/12,74-x/12,43,21][min(self.floor+1,6)]
            if self.climb_time > 10 and self.still >= 3 and y <= next_ground+2:
                self.floor += 1
                self.mode = 'walk'
                if self.floor == 1 and kind == 'barrels':
                    self.pause = 25
            elif self.climb_time > 50:
                self.mode = 'walk'
            else:
                return 2
        if self.pause:
            self.pause -= 1
            return 0
        if kind == 'barrels':
            targets = [106, 46, 106, 46, 106, 76]
            target = targets[min(self.floor, 5)]
            ground_y = [176,145+x/12,130-x/12,89+x/12,74-x/12,43][min(self.floor,5)]
            ground = y > ground_y-3
            if not ground:
                return 0
            unsafe = any(ground_y-38 < b['y'] < ground_y-5 and
                         ((vx*(target-b['x'])>0 and abs(target-b['x']) < abs(vx)*26+8)
                          or (vy>1 and abs(target-b['x'])<18)) for b,vx,vy in moving)
            unsafe = unsafe or any(vy>1 and abs(target-b['x'])<18 and
                                   ground_y-40 < b['y'] < ground_y+12 for b,vx,vy in moving)
            if abs(x-target)<30 and unsafe:
                close = next((b for b,vx,vy in moving if vy<=1 and abs(b['x']-x)<15 and abs(b['y']-(ground_y+9))<6),None)
                if close:
                    return 11 if close['x']>x else 12
                if abs(x-target)<12:
                    return 3 if target<80 else 4
                return 0
            if target-1 <= x <= target:
                nearby = [v for v in objects if v['category'] in ('Barrel', 'Fireball')
                          and abs(v['x']-x)<22 and y-35 < v['y'] < y+18]
                if nearby:
                    close = next((b for b in nearby if abs(b['x']-x)<15 and abs(b['y']-(ground_y+9))<9),None)
                    return (11 if close['x']>x else 12) if close else 0
                self.mode = 'climb'
                self.climb_time = self.still = 0
                self.climb_y = y
                self.last_y = y
                return 2
            direction = 3 if x < target-1 else 4
            hazards = [v for v in objects if v['category'] in ('Barrel','Fireball')
                       and abs(v['x']-x)<14 and abs(v['y']-(y+9))<8]
            if hazards:
                return 11 if direction == 3 else 12
            return direction
        if self.rivet_round == 1:
            return self.serpent(objects,x,y,rivets,ball_moves)
        return self.columns(objects,x,y,rivets,ball_moves)

    def columns(self,objects,x,y,rivets,ball_moves):
        ground_y = 155-28*self.floor
        if y < ground_y-3:
            return 0
        left = self.rivet_phase == 'left'
        edge = 40 if left else 116
        rivet_x = 52 if left else 104
        touching = 50 if left else 102
        row_rivet = any(v['x']==rivet_x and abs(v['y']-(ground_y+17))<3 for v in rivets)
        row_balls = [b for b,vx in ball_moves if abs(b['y']-(ground_y+9))<3]
        if row_rivet:
            if not self.excursion:
                if not left and self.floor==4 and len(rivets)==1 and any(abs(b['x']-x)<22 for b in row_balls):
                    self.excursion = True
                    return 12
                if self.floor > 0 and not (not left and self.floor==4 and len(rivets)==1) and any(abs(b['y']-(ground_y+9))<3 and abs(b['x']-x)<40 and vx*(x-b['x'])>0 for b,vx in ball_moves):
                    self.mode = 'back'
                    self.back_goal = ground_y+28
                    self.back_drop = -1
                    self.last_y = y
                    self.still = 0
                    return 5
                margin = 45 if left and self.rivet_round>=4 else 50
                if any(abs(b['x']-edge)<margin for b in row_balls):
                    return 0
                self.excursion = True
            return 3 if x < touching else 4
        if self.excursion:
            self.excursion = False
            return 12 if left else 11
        if not edge-1 <= x <= edge:
            return 3 if x < edge-1 else 4
        if self.floor == 4:
            if left:
                self.mode = 'down'
                return 5
            return 0
        upper_unsafe = False
        for b,vx in ball_moves:
            if abs(b['y']-(ground_y-19))<3:
                bx=b['x']
                bv=vx or 2
                upper_rivets={v['x'] for v in rivets if abs(v['y']-(ground_y-11))<3}
                low=32 if 52 in upper_rivets else 52
                high=120 if 104 in upper_rivets else 100
                if left and self.rivet_round>=4 and abs(bx-x)<55:
                    upper_unsafe=True
                for t in range(1,27):
                    bx+=bv
                    if bx<low:
                        bx=2*low-bx
                        bv=abs(bv)
                    elif bx>high:
                        bx=2*high-bx
                        bv=-abs(bv)
                    if t>=11 and abs(bx-x)<14:
                        upper_unsafe=True
                    if (not left or self.rivet_round>=4) and t==24 and abs(bx-edge)<55:
                        upper_unsafe=True
        if upper_unsafe:
            return 0
        self.mode = 'climb'
        self.climb_time = self.still = 0
        self.climb_y = y
        self.last_y = y
        return 2

    def serpent(self,objects,x,y,rivets,ball_moves):
        ground_y = 155-28*self.floor
        if y < ground_y-3:
            return 0
        target = [40,116,40,116,40][min(self.floor,4)]
        direction = 3 if x < target-1 else 4
        fireballs = [v for v in objects if v['category']=='Fireball']
        held = any(v['category']=='Hammer' and (v['x'],v['y'])!=(78,68)
                   and abs(v['x']-x)<13 and abs(v['y']-y)<15 for v in objects)
        if held:
            foe = next((b for b in fireballs if abs(b['y']-(ground_y+9))<8),None)
            if foe:
                return 3 if foe['x']>x else 4
        row_balls = [b for b in fireballs if abs(b['y']-(ground_y+9))<8]
        hole_threat = next((b for b in row_balls if abs(b['x']-x)<23 and
                          any(abs(v['y']-(ground_y+17))<3 and abs(v['x']-x)<16
                              and (b['x']-v['x'])*(x-v['x'])<0 for v in rivets)),None)
        if hole_threat:
            return 12 if hole_threat['x']>x else 11
        near = next((b for b in row_balls if abs(b['x']-x)<14),None)
        if near:
            return 11 if near['x']>x else 12
        if target-1 <= x <= target and self.floor < 4:
            held = any(v['category']=='Hammer' and (v['x'],v['y'])!=(78,68)
                       and abs(v['x']-x)<13 and abs(v['y']-y)<15 for v in objects)
            if held:
                return 0
            upper_unsafe = False
            for b,vx in ball_moves:
                if abs(b['y']-(ground_y-19))<3:
                    bx=b['x']
                    bv=vx or 2
                    for t in range(1,27):
                        bx+=bv
                        if bx<32:
                            bx=64-bx
                            bv=abs(bv)
                        elif bx>120:
                            bx=240-bx
                            bv=-abs(bv)
                        if t>=11 and abs(bx-x)<13:
                            upper_unsafe=True
            if upper_unsafe:
                return 0
            self.mode = 'climb'
            self.climb_time = self.still = 0
            self.climb_y = y
            self.last_y = y
            return 2
        return direction

    def explain(self):
        return {'floor': self.floor, 'mode': self.mode, 'climb_time': self.climb_time}
