# Source: f00d4e95869338cc282c772eca804678339b4096:research/jaxatari/scaffolds/common/donkeykong_sensor.py
# Source SHA-256: 677c968c08daccf5434f17f94b5143f7add1a8ef30d5764ee960ebfcd8d0d060
# Adaptation: package-relative projection import only.
"""Current-screen semantic Donkey Kong sensor shared by all three JAX arms."""
from pathlib import Path
import numpy as np
import jax.numpy as jnp
from jaxatari.rendering.jax_rendering_utils import get_base_sprite_dir
from .projection import row


def platform_boxes(image):
    """Merge equal horizontal foreground runs; short ladder rungs are excluded."""
    mask=image[...,3]>0
    boxes=[];previous={}
    for y,line in enumerate(mask):
        edges=np.diff(np.r_[False,line,False].astype(int)); current={}
        for x,end in zip(np.flatnonzero(edges==1),np.flatnonzero(edges==-1)):
            w=int(end-x)
            if w<8:continue
            key=(int(x),w)
            if key in previous:
                i=previous[key];boxes[i][3]+=1
            else:
                i=len(boxes);boxes.append([int(x),y,w,1])
            current[key]=i
        previous=current
    return boxes

class DonkeyKongSensor:
    def __init__(self,env):
        self.c=env.consts
        base=Path(get_base_sprite_dir())/'donkeykong'
        self.platforms=[platform_boxes(np.load(base/f'donkeyKong_background_level_{i}.npy')) for i in (1,2)]
        self.sizes={name:np.load(base/file).shape[:2][::-1] for name,file in {
            'Player':'mario_standing_right.npy','Hammer':'hammer_up_level_1.npy',
            'Barrel':'barrel0.npy','Fireball':'fire.npy','Kong':'donkeyKong1.npy',
            'Girlfriend':'girlfriend.npy','Rivet':'drop_pit.npy'}.items()}
    def rows(self,s,o):
        def box(cat,x,y,w,h,active=1):
            l,t=jnp.maximum(x,0),jnp.maximum(y,0);r,b=jnp.minimum(x+w,160),jnp.minimum(y+h,210)
            return row(cat,l,t,jnp.maximum(r-l,0),jnp.maximum(b-t,0),active & (r>l) & (b>t))
        rows=[box('Player',o.mario.x,o.mario.y,*self.sizes['Player']),
              box('Hammer',o.hammer.x,o.hammer.y,*self.sizes['Hammer'],~s.hammer_usage_expired),
              box('Barrel',o.barrels.x,o.barrels.y,*self.sizes['Barrel'],o.barrels.active),
              box('Fireball',o.fires.x,o.fires.y,*self.sizes['Fireball'],o.fires.active),
              box('Rivet',o.traps.x,o.traps.y,*self.sizes['Rivet'],(s.level==2)&~s.traps.triggered),
              box('Ladder',o.ladders.x,o.ladders.y,o.ladders.width,o.ladders.height,o.ladders.active),
              box('Kong',self.c.DONKEYKONG_X,self.c.DONKEYKONG_Y,*self.sizes['Kong']),
              box('Girlfriend',self.c.GIRLFRIEND_X,self.c.GIRLFRIEND_Y,*self.sizes['Girlfriend'])]
        for level,boxes in enumerate(self.platforms,1):
            rows += [box('Platform',*b,s.level==level) for b in boxes]
        show=(~s.game_started)|s.mario_reached_goal
        rows += [row('PlayerScore',0,0,0,0,active=show,value=s.game_score%(10**self.c.NUMBER_OF_DIGITS_FOR_GAME_SCORE),hud=1),
                 row('BonusPoints',0,0,0,0,active=~show,value=s.game_remaining_time%(10**self.c.NUMBER_OF_DIGITS_FOR_TIMER_SCORE),hud=1),
                 row('Lives',0,0,0,0,value=jnp.clip(s.lives,0,2),hud=1)]
        return rows
