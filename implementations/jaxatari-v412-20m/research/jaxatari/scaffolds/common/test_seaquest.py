"""Seaquest's v4.2 sensor preserves the existing public-only observation contract."""
import types
import unittest
import numpy as np
import jax.numpy as jnp
from projection import Projector

class SeaquestProjectionTests(unittest.TestCase):
    def observation(self):
        def group(n, offset):
            return types.SimpleNamespace(x=jnp.arange(n)+offset, y=jnp.arange(n)+3,
                width=jnp.full(n,8), height=jnp.full(n,5), active=jnp.ones(n),
                orientation=jnp.full(n,90), state=jnp.full(n,999), visual_id=jnp.arange(n))
        return types.SimpleNamespace(player=group(1,10), divers=group(4,20),
            enemies=group(25,30), projectiles=group(5,60), oxygen_level=jnp.int32(17),
            player_score=jnp.int32(12340), lives=jnp.int32(2), collected_divers=jnp.int32(-1))

    def test_exact_legacy_public_fields_and_order(self):
        o=self.observation()
        projector=Projector('seaquest',types.SimpleNamespace(_get_observation=lambda state:o))
        decoded=projector.decode(np.asarray(projector.pack(object())),7)
        names=['Player']+['Diver']*4+['Shark']*12+['Submarine']*12+['SurfaceSubmarine','PlayerMissile']+['EnemyMissile']*4
        expected=[]
        for category,fields in zip(names,[(int(g.x[i]),int(g.y[i]),int(g.width[i]),int(g.height[i]))
            for g in (o.player,o.divers,o.enemies,o.projectiles) for i in range(len(g.x))]):
            x,y,w,h=fields
            expected.append(dict(category=category,x=x,y=y,width=w,height=h,hud=False,orientation=None,value=None))
        for category,value in zip(['OxygenBar','PlayerScore','Lives','CollectedDivers'],[17,12340,2,-1]):
            expected.append(dict(category=category,x=0,y=0,width=0,height=0,hud=True,orientation=None,value=value))
        self.assertEqual(decoded,dict(objects=expected,episode_step=7))
        self.assertEqual(projector.version,'jaxatari-seaquest-objects-v1')

    def test_inactive_objects_do_not_cross_boundary(self):
        o=self.observation();o.enemies.active=jnp.zeros(25);o.divers.active=jnp.zeros(4)
        projector=Projector('seaquest',types.SimpleNamespace(_get_observation=lambda state:o))
        objects=projector.decode(np.asarray(projector.pack(None)),0)['objects']
        self.assertEqual(len(objects),10)
        self.assertFalse(any(x['category'] in ['Diver','Shark','Submarine','SurfaceSubmarine'] for x in objects))
        for x in objects:
            self.assertEqual(set(x),{'category','x','y','width','height','hud','orientation','value'})

if __name__=='__main__': unittest.main()
