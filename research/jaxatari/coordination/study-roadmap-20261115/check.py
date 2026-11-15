#!/usr/bin/env python3
"""Recompute the numbers and contract differences quoted in README.md.

Arithmetic and recipe compilation only: no simulator import, no reservation, no run.
From the repository root:  PYTHONPATH=src <python> <this file>
The detectable-effect table needs scipy (present in the installation interpreter).
"""
from itertools import combinations
from math import comb, sqrt
import json

# --- 1. Resolved contracts of the proposed arms differ in the named field only ---
from jaxatari_harness.configuration import compile_run
from jaxatari_harness.tool_offers import operations

BASE = {'task': {'game': 'seaquest'}, 'objective': {'metric': 'episode_return'}}
ARMS = {
    'free/sync': {'tools': 'free', 'tests': {'mode': 'sync'}},
    'free/async (default)': {'tools': 'free'},
    'tests/trajectory': {'tools': 'policy-tests', 'feedback': 'trajectory'},
    'tests/scalar': {'tools': 'policy-tests', 'feedback': 'scalar'},
    'tests/blind': {'tools': 'policy-tests', 'feedback': 'blind'},
    'free/fixed, no validation': {'tools': 'free', 'starts': {'mode': 'fixed', 'validation_panels': 0}},
    'free/fresh': {'tools': 'free', 'starts': {'mode': 'fresh'}},
}
PAIRS = (('S1', 'free/sync', 'tests/trajectory'), ('S1, defaults', 'free/async (default)', 'tests/trajectory'),
         ('S2', 'tests/trajectory', 'tests/scalar'), ('S2, floor', 'tests/trajectory', 'tests/blind'),
         ('S3', 'free/fixed, no validation', 'free/fresh'), ('S3, defaults', 'free/async (default)', 'free/fresh'),
         ('sync/async', 'free/sync', 'free/async (default)'))
recipes = {name: compile_run({**BASE, **arm}) for name, arm in ARMS.items()}
print('Contract differences (hash prefixes are of the resolved recipes):')
for label, a, b in PAIRS:
    ca, cb = (recipes[x].as_dict()['contract'] for x in (a, b))
    fields = sorted(k for k in set(ca) | set(cb) if ca.get(k) != cb.get(k))
    oa, ob = operations(ca), operations(cb)
    ops = sorted(k for k in set(oa) | set(ob) if oa.get(k) != ob.get(k))
    print(f'  {label}: {a} {recipes[a].sha256[:12]} vs {b} {recipes[b].sha256[:12]}: '
          f'contract fields {fields}; operation groups {ops}')

print('Second game: the S1 arms compiled for Ms. Pac-Man against the Seaquest contracts')
for name in ('free/sync', 'tests/trajectory'):
    other = compile_run({**BASE, **ARMS[name], 'task': {'game': 'mspacman'}})
    ca, cb = recipes[name].as_dict()['contract'], other.as_dict()['contract']
    print(f'  {name}: mspacman {other.sha256[:12]}; contract fields differing from seaquest:',
          sorted(k for k in set(ca) | set(cb) if ca.get(k) != cb.get(k)))
search = compile_run({'task': {'game': 'kingkong'}, 'search': 'independent',
                      'budget': {'frames': 2_001_000, 'seconds': 7200}}).as_dict()['contract']
revision = compile_run({'task': {'game': 'kingkong'}, 'search': 'revision',
                        'budget': {'frames': 2_001_000, 'seconds': 7200}}).as_dict()['contract']
tests = compile_run({'task': {'game': 'kingkong'}, 'tools': 'policy-tests',
                     'objective': {'metric': 'episode_return'}}).as_dict()['contract']
differing = sorted(k for k in set(search) | set(tests) if search.get(k) != tests.get(k))
print(f'  search (independent) vs autonomous policy-tests: {len(differing)} contract fields {differing}')
print('  search independent vs revision:', sorted(k for k in set(search) | set(revision) if search.get(k) != revision.get(k)),
      {k: (search['search_contract'][k], revision['search_contract'][k]) for k in search['search_contract']
       if search['search_contract'][k] != revision['search_contract'][k]})

# --- 2. Exact two-sided rank-sum floors with n runs per arm ---
def tail(n):
    counts = {}
    for chosen in combinations(range(2 * n), n):
        u = sum(c - i for i, c in enumerate(chosen))
        counts[u] = counts.get(u, 0) + 1
    total, cumulative, rows = comb(2 * n, n), 0, []
    for u in sorted(counts):
        cumulative += counts[u]
        rows.append((u, min(1.0, 2 * cumulative / total)))
    return rows
print('\nOne game, n runs per arm: smallest exact two-sided p, and most inversions U with p < 0.05')
for n in (3, 4, 5, 6, 8):
    rows = tail(n)
    below = [u for u, p in rows if p < 0.05]
    print(f'  n={n}: min p={rows[0][1]:.4f}; U <= {max(below) if below else "none"} of {n * n}')
print('Several games, complete separation in the same direction in every game:')
for games, n in ((2, 2), (3, 2), (2, 3), (2, 4), (2, 5)):
    print(f'  {games} games x {n} per arm ({2 * games * n} runs): min p={2 / comb(2 * n, n) ** games:.5f}')

counts4 = {}                                                 # two games x 4 per arm: inversions over both games
for chosen in combinations(range(8), 4):
    u = sum(c - i for i, c in enumerate(chosen))
    counts4[u] = counts4.get(u, 0) + 1
for limit in range(0, 8):
    ways = sum(counts4[a] * counts4[b] for a in counts4 for b in counts4 if a + b <= limit)
    print(f'  2 games x 4 per arm, at most {limit} of 32 within-game pairs inverted: p={min(1.0, 2 * ways / 70 ** 2):.4f}')

# --- 3. Detectable standardized difference (two-sample t, alpha 0.05 two-sided, power 0.8) ---
try:
    from scipy import stats
    def power(n, d):
        df, shift = 2 * n - 2, d * sqrt(n / 2)
        crit = stats.t.ppf(0.975, df)
        return 1 - stats.nct.cdf(crit, df, shift) + stats.nct.cdf(-crit, df, shift)
    print('\nn per arm: detectable d; as relative difference at CV 0.11 / 0.55; power at d=1; SD interval factor')
    for n in (3, 4, 5, 6, 8, 12, 16):
        lo, hi = 0.05, 4.0
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if power(n, mid) < 0.8 else (lo, mid)
        df = n - 1
        print(f'  n={n}: d={hi:.2f}; {hi * 0.11:.0%} / {hi * 0.55:.0%}; power(d=1)={power(n, 1.0):.2f}; '
              f'SD x{sqrt(df / stats.chi2.ppf(0.975, df)):.2f}..x{sqrt(df / stats.chi2.ppf(0.025, df)):.2f}')
    print(f'  SD pooled over four cells of four runs (12 df): x{sqrt(12 / stats.chi2.ppf(0.975, 12)):.2f}..x{sqrt(12 / stats.chi2.ppf(0.025, 12)):.2f}')
except ImportError:
    print('\nscipy unavailable: detectable-effect table skipped')

# --- 4. Same-condition replicate sets in the tree (results/context/README.md, A3.2 contract) ---
def cv(values):
    mean = sum(values) / len(values)
    return sqrt(sum((v - mean) ** 2 for v in values) / (len(values) - 1)) / mean
print('\nBetween-run CV, n=3 each: Donkey Kong %.2f, King Kong %.2f'
      % (cv([103600, 261700, 115500]), cv([1666.25, 1378.75, 1386.25])))

# --- 5. Cost arithmetic from recorded figures ---
LEARN_S, LEARN_F, CAP_F, EPISODES = 7200, 1_000_000, 108_000, 20
eval_frames = EPISODES * CAP_F
# Three recorded rates, none of them a measurement of a capped 20-episode evaluation in this framework:
pilot = (10_316 / 13.399, 10_526 / 28.545)                 # the two pilot evaluation episodes, whole-episode seconds
diagnostic = 63_983_831 / (24 * 3600 + 31 * 60 + 37)        # mod-transfer diagnostic, 27-28 October, startup included
decisions = CAP_F // 4
warmed = EPISODES * (13.4 + decisions * 279.2e-6)           # 6 October warmed cost plus the shorter pilot episode
times = {'warmed': warmed, 'diagnostic': eval_frames / diagnostic, 'pilot, slower episode': eval_frames / min(pilot)}
print(f'\nPilot evaluation episodes: {pilot[0]:.0f} and {pilot[1]:.0f} frames/s; diagnostic aggregate {diagnostic:.0f} frames/s')
print(f'Evaluation per run: at most {eval_frames:,} frames')
for label, seconds in times.items():
    print(f'  {label}: {seconds:.0f} s ({seconds / 60:.0f} min); share of serial wall-clock {seconds / (LEARN_S + seconds):.0%}; '
          f'halving evaluation saves {seconds / 2 / (LEARN_S + seconds):.0%}')
print(f'800,000-frame horizon instead: {EPISODES * 800_000:,} frames, '
      f'{EPISODES * 800_000 / diagnostic / 3600:.1f} h per policy at the diagnostic rate')
print('runs: learning cap h / learning frames / evaluation seeds / evaluation frames / '
      'evaluation h and serial total h at the warmed, diagnostic and slower pilot rates')
for label, runs in (('S1 one game x 5', 10), ('S1 two games x 4', 16), ('S1+S2 two games x 4', 24), ('S3 one game x 5', 10)):
    print(f'  {label}: {runs} runs: {runs * LEARN_S / 3600:.0f} / {runs * LEARN_F / 1e6:.0f}M / {runs * EPISODES} / '
          f'{runs * eval_frames / 1e6:.2f}M / ' + ', '.join(f'{runs * s / 3600:.1f}' for s in times.values()) + ' / '
          + ', '.join(f'{runs * (LEARN_S + s) / 3600:.0f}' for s in times.values()))
print(f'  S4: 16 policies x 2 changed conditions = 32 evaluations: {32 * eval_frames / 1e6:.2f}M frames, '
      + ', '.join(f'{32 * s / 3600:.1f}' for s in times.values()) + ' h')
FREE, PREFLIGHT = 16.0, 3.8                                 # GiB; df on 15 November 2026
kept_pilot = 38 / 1024 * LEARN_F / 49_753                   # GiB per 1M frames, linear from the 38 MiB pilot
for label, kept in (('preflight sizing 3.5 GiB/run', 3.5), (f'pilot extrapolation {kept_pilot:.2f} GiB/run', kept_pilot)):
    print(f'Disk, {label}: {int((FREE - PREFLIGHT) // kept) + 1} runs start before the {PREFLIGHT} GiB preflight fails')
