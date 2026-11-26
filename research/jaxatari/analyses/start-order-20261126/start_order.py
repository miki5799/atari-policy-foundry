"""Run: PYTHONPATH=src .venv/bin/python research/jaxatari/analyses/start-order-20261126/start_order.py SIMULATOR GAME[,GAME...]

Does a random NOOP start diversify episodes, depending on FIRE before or after the NOOPs?

For each game and k = 0..30: reset with a fixed key, run the start (order), then a fixed
pseudo-random action sequence. Counts distinct outcomes over k. One outcome means the
NOOP count has no effect on the episode.
"""
import hashlib, json, sys
import numpy as np
import jax, jax.numpy as jnp
from jaxatari_harness.environments.runtime import Runtime

GAMES = sys.argv[2].split(',')
SIM = sys.argv[1]
FIRE = 1
L = 600  # native frames after handoff


def digest(tree):
    h = hashlib.sha256()
    for leaf in jax.tree_util.tree_leaves(tree):
        h.update(np.asarray(leaf).tobytes())
    return h.hexdigest()[:12]


out = {}
for game in GAMES:
    rt = Runtime(game, simulator=SIM)
    env, amap, pack = rt._env, rt._action_map, rt._pack
    step = jax.jit(lambda s, a: env.step(s, amap[a]))
    rng = np.random.default_rng(0)
    tail = np.repeat(rng.integers(0, 18, L // 4), 4)
    res = {}
    for seed in (1, 2, 3):
        _, s0 = env.reset(jax.random.PRNGKey(seed))
        # NOOP-only evolution from reset: does the screen/state change without input?
        s, obs_seen, state_seen, start_reward = s0, set(), set(), 0.0
        for i in range(31):
            obs_seen.add(digest(pack(s))); state_seen.add(digest(s))
            _, s, r, d, _ = step(s, 0)
            start_reward += float(r)
        row = {'noop_obs_distinct_k0_30': len(obs_seen), 'noop_state_distinct_k0_30': len(state_seen),
               'noop_start_reward': start_reward}
        for order in ('noops', 'noops_fire', 'fire_noops'):
            outcomes, handoffs = set(), set()
            for k in range(31):
                seq = ([0] * k + [FIRE]) if order == 'noops_fire' else ([FIRE] + [0] * k) if order == 'fire_noops' else [0] * k
                s, done = s0, False
                for a in seq:
                    _, s, r, d, _ = step(s, a); done |= bool(d)
                handoffs.add(digest(pack(s)))
                ret = 0.0
                for a in tail:
                    _, s, r, d, _ = step(s, int(a)); ret += float(r)
                    if bool(d): break
                outcomes.add((digest(pack(s)), ret))
            row[order] = {'handoff_obs_distinct': len(handoffs), 'outcomes_distinct': len(outcomes)}
        res[seed] = row
    out[game] = res
    print(game, json.dumps(res), flush=True)
