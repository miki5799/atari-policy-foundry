"""Capture a planner failure and re-run the search on it offline."""
import importlib.util
from collections import deque
from arcade.object_env import ProbeEnvironment

spec = importlib.util.spec_from_file_location("a", "envs/bankheist/policies/driver.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
cases = []
policy = m.make_policy()
with ProbeEnvironment("bankheist", seed=0) as env:
    obs = env.reset(seed=0); policy.reset()
    for step in range(1, 4000):
        a = policy.act(obs); ex = policy.explain()
        if ex["mode"] == "adrift" and len(cases) < 6:
            car = obs.first("Player")
            cases.append((step, m.cell_of(car.x, car.y),
                          [m.cell_of(b.x, b.y) for b in obs.of("Bank")],
                          [m.cell_of(c.x, c.y) for c in obs.objects if c.category == "Police"],
                          dict(policy.blocked)))
        t = env.step(a); obs = t.observation
        if t.terminated or t.truncated:
            break

for step, start, banks, cops, blocked in cases:
    graph = m.OPEN
    reach = {start} if start in graph else set()
    q = deque(reach)
    while q:
        c = q.popleft()
        for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
            n = ((c[0] + dx) % 160, c[1] + dy)
            if n in graph and n not in reach:
                reach.add(n); q.append(n)
    print(f"step {step} car={start} in_OPEN={start in graph} reachable={len(reach)} "
          f"banks={banks} bank_touching_reach="
          f"{[b for b in banks if any(((b[0]+dx) % 160, b[1]+dy) in reach for dx, dy in ((2,0),(-2,0),(0,2),(0,-2)))]}"
          f" retired_edges={len(blocked)}")
