"""Figures for the manuscript skeleton.

    python manuscript/figures/make_figures.py extract   # local run store -> data.json
    python manuscript/figures/make_figures.py           # data.json -> fig*.pdf / fig*.png

`extract` reads the untracked run store of the main checkout (`.runs/`) and the
committed records under `research/`; plotting needs only the committed data.json.
FIGURES.md holds the captions.
"""
from __future__ import annotations

import base64
import difflib
import gzip
import json
import math
import re
import statistics
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = HERE / 'data.json'
P1 = ROOT / 'research/jaxatari/evaluations/p1-mechanism-interventions-20261208/RESULTS.json'
LASER = ROOT / 'research/jaxatari/evaluations/montezuma-phase-ablation-20261208'
BASELINES = ROOT / 'research/jaxatari/analyses/matched-protocol-baselines-20261208/RESULTS.json'
P0 = ROOT / 'research/jaxatari/analyses/p0-mechanism-verification-20261208/README.md'
L0 = ROOT / 'research/jaxatari/analyses/l0-policy-mechanisms-20261208'

# ----------------------------------------------------------------------------
# Extraction
# ----------------------------------------------------------------------------

LADDER_GAMES = ['donkeykong', 'montezumarevenge', 'frostbite', 'kangaroo', 'kingkong',
                'mspacman', 'seaquest', 'venture']
ANATOMY = {'frostbite': 'apf6-frostbite-d-20261207-a01',
           'donkeykong': 'apf6-donkeykong-d-20261207-a01'}
STRATA = {'frostbite': 'apf6-frostbite-d-20261207-a01',
          'donkeykong': 'apf6-donkeykong-d-20261207-a01',
          'montezumarevenge': 'apf6-montezumarevenge-d-20261207-a01',
          'asterix': 'apf6t-asterix-l1-20261204-a01'}
SEAQUEST10 = ['s1-b1-seaquest-free-20261116-a02', 'classic-seaquest-20261119-a01',
              'custom-s1-b1-seaquest-tests-20261118-a01', 's2-b1-seaquest-tests-20261116-a01',
              'custom-s1-b1-seaquest-free-20261118-a01', 'custom-s2-b1-seaquest-scalar-20261118-a01',
              'custom-classic-seaquest-20261119-a01', 's1-b1-seaquest-tests-20261116-a02',
              'custom-s2-b1-seaquest-tests-20261118-a03', 's2-b1-seaquest-scalar-20261116-a01']

# How a learner's tool call is assigned to activity lanes (a call can sit in several).
LANES = {
    'probe': re.compile(r"\brequest\(|from environment import|explore\.py|probe\.py"),
    'analyse': re.compile(r"history_rows|inspect_run|deaths\.py|samples\.py|import reports"),
    'edit': re.compile(r"(>\s*policy\.py)|(p\s*=\s*'policy\.py')|(\bcp\s+\S+\s+policy\.py)"
                       r"|(sed -i[^\n]*policy\.py)"),
    'test': re.compile(r"lab\.py test"),
}
TOOL_LANES = {'game_open': 'probe', 'game_reset': 'probe', 'game_step': 'probe',
              'game_rollout': 'probe', 'game_clone': 'probe', 'game_restore': 'probe',
              'read_history': 'analyse', 'write_policy': 'edit', 'edit_policy': 'edit',
              'test_policy': 'test'}


def runs_root() -> Path:
    common = subprocess.run(['git', 'rev-parse', '--path-format=absolute', '--git-common-dir'],
                            cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    return Path(common).parent / '.runs'


def evaluation(runs: Path, game: str, run: str, episodes: bool = True) -> dict | None:
    path = runs / game / f'{run}-eval' / 'private' / 'result.json'
    if not path.exists():
        return None
    d = json.loads(path.read_text())
    sc = d.get('scoring', {})
    eps = d.get('episodes', [])
    r108 = [(e.get('checkpoint_returns') or {}).get('108000') for e in eps]
    seen = [r for r in r108 if r is not None]
    out = {'status': sc.get('status'), 'mean': sc.get('primary_mean'),
           'mean108': (sc.get('checkpoint_means') or {}).get('108000'),
           # Incomplete evaluations: mean over the episodes that reached the 108k checkpoint.
           'avail108': sum(seen) / len(seen) if seen else None, 'valid108': len(seen),
           'sha': (d.get('policy_sha256') or '')[:12], 'n': len(eps)}
    if episodes:
        out['r108'] = r108
        out['returns'] = [e.get('return') for e in eps]
        out['outcomes'] = [e.get('outcome') for e in eps]
        out['frames'] = [e.get('native_frames') for e in eps]
    return out


def loc(path: Path) -> int:
    return path.read_bytes().count(b'\n')


def candidates(runs: Path, game: str, run: str) -> list[Path]:
    d = runs / game / run / 'private' / 'candidates'
    return sorted(d.glob('*.py'), key=lambda p: p.stat().st_mtime)


def tool_calls(transcript: Path) -> tuple[list[dict], list[dict]]:
    """Tool calls with their lanes, and every test record, from a radix transcript."""
    calls, tests, started = [], [], {}
    with gzip.open(transcript, 'rt') as fh:
        for line in fh:
            r = json.loads(line)
            if r.get('kind') == 'tool_started':
                args = r.get('arguments') or ''
                try:
                    a = json.loads(args)
                    text = a.get('cmd') if isinstance(a, dict) and 'cmd' in a else args
                except ValueError:
                    text = args
                text = text if isinstance(text, str) else json.dumps(text)
                lanes = {TOOL_LANES[r['tool']]} if r.get('tool') in TOOL_LANES else set()
                if r.get('tool') == 'exec_command':
                    lanes |= {k for k, rx in LANES.items() if rx.search(text)}
                started[r.get('call_id')] = r.get('attempt')
                calls.append({'turn': r.get('attempt'), 'tool': r.get('tool'), 'lanes': sorted(lanes)})
            elif r.get('kind') == 'tool_result' and 'captured_b64' in r:
                try:
                    d = json.loads(base64.b64decode(r['captured_b64']))
                except ValueError:
                    continue
                if not isinstance(d, dict) or 'policy_sha256' not in d or 'episodes' not in d:
                    continue
                eps = d['episodes']
                tests.append({'turn': started.get(r.get('call_id'), r.get('attempt')),
                              'sha': d['policy_sha256'][:12], 'fold': d.get('fold'),
                              'returns': [e.get('return') for e in eps],
                              'decisions': [e.get('decisions') for e in eps],
                              'ends': [e.get('episode_end') for e in eps]})
    return calls, tests


def strata(files: list[Path]) -> list[list[int]]:
    """Lines of each candidate by the candidate that introduced them (git-of-Theseus).

    Lines are compared with all whitespace removed, so re-indentation keeps a
    line's origin; blank lines count, so totals equal the file's line count."""
    prev_keys, prev_cohort, rows = [], [], []
    for k, f in enumerate(files):
        keys = [re.sub(r'\s+', '', s) for s in f.read_text().splitlines()]
        cohort = [k] * len(keys)
        sm = difflib.SequenceMatcher(None, prev_keys, keys, autojunk=False)
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == 'equal':
                cohort[j1:j2] = prev_cohort[i1:i2]
        rows.append([cohort.count(c) for c in range(len(files))])
        prev_keys, prev_cohort = keys, cohort
    return rows


def p0_seaquest_table() -> dict:
    """Predicate and LOC per policy, from P0 section 1."""
    out = {}
    for line in P0.read_text().splitlines():
        m = re.match(r"\| `([^`]+)` \(([^)]*)\) \|", line)
        if not m:
            continue
        cells = [c.strip() for c in line.strip('|').split('|')]
        loc_m = re.search(r'(\d+)\)?$', m.group(2))
        out[m.group(1)] = {'loc': int(loc_m.group(1)) if loc_m else None,
                           'predicate': cells[-1]}
    return out


def extract() -> None:
    runs = runs_root()
    data: dict = {'source': 'make_figures.py extract', 'ladder': {}, 'l0': [], 'anatomy': {},
                  'strata': {}, 'seaquest10': [], 'coded': []}

    # Same-model ladder (GPT-6.1-sol), one learner per cell.
    for g in LADDER_GAMES:
        cells = {}
        for cond in ('l0', 'l1', 'd'):
            hits = sorted(p.name[:-5] for p in (runs / g).glob(f'apf6-{g}-{cond}-202612*-a01-eval'))
            hits = [h for h in hits if not h.endswith(('-r1', '-pin16e8'))]
            if hits:
                run = hits[-1]
                cells[cond] = {'run': run, **(evaluation(runs, g, run) or {'status': 'no result'})}
        data['ladder'][g] = cells

    # Every L0 policy of the two study models, one entry per distinct policy.
    seen = {}
    for p in sorted(runs.glob('*/apf6*-l0-*-eval')):
        run = p.name[:-5]
        if re.search(r'glm|qwen', run):
            continue
        model = 'sol' if run.startswith('apf6-') else 'deepseek'
        ev = evaluation(runs, p.parent.name, run, episodes=False)
        if ev is None:
            continue
        key = ev['sha']
        plain = not run.endswith(('-r1', '-pin16e8'))
        if key in seen and not (plain and not seen[key]['plain']):
            continue
        seen[key] = {'game': p.parent.name, 'run': run, 'model': model, 'plain': plain, **ev}
    data['l0'] = sorted(seen.values(), key=lambda e: (e['game'], e['model'], e['run']))

    # Anatomy of two discovery runs.
    for g, run in ANATOMY.items():
        files = candidates(runs, g, run)
        cand = [{'k': i + 1, 'sha': f.stem[:12], 'loc': loc(f)} for i, f in enumerate(files)]
        calls, tests = tool_calls(runs / g / run / 'private' / 'radix-transcript.jsonl.gz')
        index = {c['sha']: c['k'] for c in cand}
        for t in tests:
            t['k'] = index.get(t['sha'])
        data['anatomy'][g] = {'run': run, 'candidates': cand, 'calls': calls, 'tests': tests}

    # Code stratigraphy, with the zero-shot programs of the same game as reference.
    for g, run in STRATA.items():
        files = candidates(runs, g, run)
        model = 'sol' if run.startswith('apf6-') else 'deepseek'
        refs = []
        for p in sorted((runs / g).glob(f"{'apf6' if model == 'sol' else 'apf6t'}-{g}-l0-*")):
            pol = p / 'private' / 'frozen' / 'policy.py'
            if p.name.endswith('-eval') or not pol.exists():
                continue
            refs.append({'run': p.name, 'loc': loc(pol)})
        data['strata'][g] = {'run': run, 'model': model, 'rows': strata(files),
                             'sha': [f.stem[:12] for f in files], 'l0': refs}

    # Ten historical Seaquest policies under the unlimited-oxygen modification (P0 section 1).
    table = p0_seaquest_table()

    def scored(name: str) -> list[dict]:
        # Episodes that count: one base episode of an incomplete evaluation hit a policy timeout.
        eps = json.loads((runs / 'seaquest' / name / 'private' / 'result.json').read_text())['episodes']
        return [e for e in eps if e.get('scoring_eligible', True)]

    for run in SEAQUEST10:
        base = evaluation(runs, 'seaquest', run, episodes=False)
        mod = scored(f'{run}-mod-unlimited-oxygen')
        data['seaquest10'].append({
            'run': run, 'sha': base['sha'], 'status': base['status'], **table.get(run, {}),
            'base': [e.get('return') for e in scored(f'{run}-eval')],
            'unlimited': [e.get('return') for e in mod],
            'unlimited_outcomes': [e.get('outcome') for e in mod]})

    # Rubric-coded zero-shot policies (L0 analysis), with their held-out score.
    for name in ('coded-search-games.json', 'coded-sequential-games.json'):
        for p in json.loads((L0 / name).read_text()):
            game, _, _, run = p['file'][:-3].split('__')
            ev = evaluation(runs, game, run, episodes=False) or {}
            data['coded'].append({'game': game, 'run': run,
                                  'model': 'sol' if run.startswith('apf6-') else 'deepseek',
                                  'mechanisms': p['mechanisms'], 'level': p['adaptation_level'],
                                  'mean108': ev.get('mean108'), 'avail108': ev.get('avail108'),
                                  'valid108': ev.get('valid108'), 'status': ev.get('status')})

    # Intervention cells (committed P1 record).
    r = json.loads(P1.read_text())
    data['p1'] = {k: {'mods': v['mods'], 'sticky': v['sticky'], 'cap_frames': v['cap_frames'],
                      'returns': [e['return'] for e in v['episodes']],
                      'seeds': [e['seed'] for e in v['episodes']],
                      'decisions': [e['decisions'] for e in v['episodes']],
                      'outcomes': [e['outcome'] for e in v['episodes']],
                      'telemetry': [e.get('telemetry') for e in v['episodes']]}
                  for k, v in r.items()}

    # Montezuma's Revenge D: the laser-phase ablation (committed record).
    sweeps = json.loads((LASER / 'phase_sweeps_6k.json').read_text())
    held = json.loads((LASER / 'eval20_27000.json').read_text())
    keep = ('seed', 'native_noop', 'effective_noop', 'return', 'first_kl_clean', 'laser_deaths')
    data['laser'] = {name: {cond: [{k: row[k] for k in keep} for row in cells[cond]['rows']]
                            for cond in ('original', 'ablated')}
                     for name, cells in (('noop', sweeps['native_0_30']), ('cycle', sweeps['cycle_128']),
                                         ('heldout', held['eval_20']))}

    # Sticky actions at p = 0.25 (matched-protocol record), against the held-out 108k returns.
    b = json.loads(BASELINES.read_text())
    featured = {f['run_id']: f for f in b['featured_policies']}
    data['sticky'] = []
    for cell in b['matched_evaluations'].values():
        if cell['sticky'] != 0.25:
            continue
        run = cell['policy'].split('/')[2]
        f = featured[run]
        ref = evaluation(runs, cell['game'], run)
        assert ref['sha'] == f['policy_sha256_12'] and abs(ref['mean108'] - f['sticky0_108k_mean']) < 1
        data['sticky'].append({'game': cell['game'], 'run': run, 'model': f['model'], 'arm': f['arm'],
                               'sha': ref['sha'], 'returns': cell['returns'], 'ref': ref['r108']})

    DATA.write_text(json.dumps(data, separators=(',', ':')) + '\n')
    print(f'wrote {DATA.relative_to(ROOT)} ({DATA.stat().st_size // 1024} KiB)')


# ----------------------------------------------------------------------------
# Plotting
# ----------------------------------------------------------------------------

INK, INK2, INK3, RULE = '#191919', '#666666', '#9c9c9c', '#c9c9c9'
GRID, AXIS, MID = '#e7e7e7', '#c2c2c2', '#efefef'
BLUE, ORANGE, AQUA, YELLOW = '#257de0', '#f47230', '#00b894', '#f2a600'
RAMP = {150: '#b6d5f8', 250: '#84b9f3', 450: '#257de0', 700: '#0e3d7e'}
BG_EXP, BG_LEARN, BG_EVAL = '#f3f4ef', '#eef4fc', '#fdf1eb'      # docs/assets/method.svg
T_EXP, T_LEARN, T_EVAL = '#52514e', '#1c5cab', '#b4461b'
GAME = {'donkeykong': 'Donkey Kong', 'montezumarevenge': "Montezuma's Revenge",
        'frostbite': 'Frostbite', 'kangaroo': 'Kangaroo', 'kingkong': 'King Kong',
        'mspacman': 'Ms. Pac-Man', 'seaquest': 'Seaquest', 'venture': 'Venture',
        'asterix': 'Asterix', 'asteroids': 'Asteroids', 'bankheist': 'Bank Heist',
        'breakout': 'Breakout', 'enduro': 'Enduro', 'gravitar': 'Gravitar',
        'phoenix': 'Phoenix', 'skiing': 'Skiing'}
MODEL = {'sol': 'GPT-6.1-sol', 'deepseek': 'DeepSeek-v4.1-flash'}


def human(v, _pos=None) -> str:
    if v == 0:
        return '0'
    a, sign = abs(v), '−' if v < 0 else ''
    for div, suffix in ((1e6, 'M'), (1e3, 'k')):
        if a >= div:
            return f'{sign}{a / div:g}{suffix}'
    return f'{sign}{a:g}'


def setup():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        'font.family': ['Helvetica Neue', 'Arial', 'DejaVu Sans'],   # per-glyph fallback
        'font.monospace': ['Menlo', 'DejaVu Sans Mono'],
        'font.size': 7, 'axes.labelsize': 7, 'xtick.labelsize': 6.5, 'ytick.labelsize': 6.5,
        'legend.fontsize': 6.5, 'text.color': INK, 'axes.labelcolor': INK,
        'xtick.color': INK2, 'ytick.color': INK2, 'axes.edgecolor': AXIS, 'axes.linewidth': 0.6,
        'xtick.major.width': 0.6, 'ytick.major.width': 0.6, 'xtick.major.size': 2.5,
        'ytick.major.size': 2.5, 'xtick.minor.size': 0, 'ytick.minor.size': 0,
        'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True,
        'grid.color': GRID, 'grid.linewidth': 0.5, 'grid.linestyle': '-', 'axes.axisbelow': True,
        'legend.frameon': False, 'legend.handlelength': 1.2, 'legend.borderaxespad': 0.2,
        'lines.linewidth': 1.2, 'lines.solid_capstyle': 'round', 'pdf.fonttype': 42,
        'ps.fonttype': 42, 'figure.dpi': 100, 'savefig.dpi': 220, 'savefig.facecolor': 'white',
    })
    return plt


def head(ax, letter: str, text: str = '', dx: float = -16) -> None:
    ax.annotate(letter, (0, 1), xycoords='axes fraction', xytext=(dx, 7), textcoords='offset points',
                fontsize=8.5, fontweight='bold', ha='left', va='bottom')
    if text:
        ax.annotate(text, (0, 1), xycoords='axes fraction', xytext=(dx + 10, 7),
                    textcoords='offset points', fontsize=7.5, ha='left', va='bottom')


def symlog(ax, axis: str = 'y', linthresh: float = 100, ticks=(0, 1e2, 1e3, 1e4, 1e5, 1e6)) -> None:
    from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator
    (ax.set_yscale if axis == 'y' else ax.set_xscale)('symlog', linthresh=linthresh, linscale=0.5)
    a = ax.yaxis if axis == 'y' else ax.xaxis
    a.set_major_locator(FixedLocator(ticks))
    a.set_major_formatter(FuncFormatter(human))
    a.set_minor_locator(NullLocator())


def save(fig, name: str) -> None:
    for ext in ('pdf', 'png'):
        fig.savefig(HERE / f'{name}.{ext}', bbox_inches='tight', pad_inches=0.03)
    print(f'wrote {name}.pdf/.png')


def code(ax, x, y, lines, size=5.6, step=1.45, **kw):
    """Monospace lines; a line may be (text, mark_colour) to get a coloured bar at its left."""
    for i, line in enumerate(lines):
        text, mark = (line, None) if isinstance(line, str) else line
        ax.text(x, y - i * step, text, family='monospace', fontsize=size, color=INK, va='top', ha='left', **kw)
        if mark:
            ax.plot([x - 0.9, x - 0.9], [y - i * step - 0.15, y - i * step - 1.2], color=mark, lw=2.2,
                    solid_capstyle='butt', **({'transform': kw['transform']} if 'transform' in kw else {}))


# --- method ---------------------------------------------------------

def fig_method(plt, d) -> None:
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon
    fig = plt.figure(figsize=(7.2, 3.0))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 144)
    ax.set_ylim(0, 60)
    ax.axis('off')

    def box(x, y, w, h, fc, ec='none', r=1.4, lw=0.7, z=1):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad=0,rounding_size={r}',
                                    fc=fc, ec=ec, lw=lw, zorder=z))

    def arrow(p, q, color=INK2, rad=0.0, lw=0.8, z=3):
        ax.add_patch(FancyArrowPatch(p, q, arrowstyle='-|>', mutation_scale=6.5, color=color, lw=lw,
                                     connectionstyle=f'arc3,rad={rad}', zorder=z, shrinkA=0, shrinkB=0))

    def t(x, y, s, **kw):
        kw.setdefault('fontsize', 6.3)
        kw.setdefault('color', INK)
        kw.setdefault('ha', 'left')
        kw.setdefault('va', 'center')
        ax.text(x, y, s, **kw)

    def page(x, y, w, h, lines, label):
        f = 2.0
        ax.add_patch(Polygon([(x, y), (x + w, y), (x + w, y + h - f), (x + w - f, y + h), (x, y + h)],
                             closed=True, fc='white', ec=INK2, lw=0.7, zorder=4))
        ax.add_patch(Polygon([(x + w - f, y + h), (x + w - f, y + h - f), (x + w, y + h - f)],
                             closed=True, fc=MID, ec=INK2, lw=0.6, zorder=5))
        for i, s in enumerate(lines):
            t(x + 1.0, y + h - 3.2 - i * 2.25, s, family='monospace', fontsize=4.6, color=INK2, zorder=6)
        t(x + w / 2, y - 1.8, label, family='monospace', fontsize=5.8, ha='center', zorder=6)

    def mark(x, y, on):
        ax.scatter([x], [y], s=16 if on else 12, facecolor=T_LEARN if on else 'white',
                   edgecolor=T_LEARN if on else INK3, lw=0.8, zorder=5)

    # Panels
    box(1, 1, 64, 58, BG_LEARN)
    box(67, 1, 37, 58, BG_EVAL)
    box(106, 1, 37, 58, BG_EXP)
    for x, letter, name, sub, col in ((3.5, 'a', 'LEARNING', 'the model writes a program', T_LEARN),
                                      (69.5, 'b', 'EVALUATION', 'the program plays alone', T_EVAL),
                                      (108.5, 'c', 'DIAGNOSIS', 'world × mechanism', T_EXP)):
        t(x, 55.5, letter, fontsize=8.5, fontweight='bold')
        t(x + 3.2, 55.5, name, fontsize=7, fontweight='bold', color=col)
        t(x + 3.2, 52.2, sub, fontsize=6.3, color=INK2)

    # a. Learning: model -> policy.py -> tests / game -> back to the model
    box(4, 30, 16, 15, 'white', ec=RULE)
    t(12, 40.6, 'Language model', ha='center', fontweight='bold')
    t(12, 36.4, 'fixed weights;\nacts as a\ncoding agent', ha='center', fontsize=5.6, color=INK2)
    page(26.5, 30, 12.5, 15, ['class Policy:', '  def act(self,', '      obs):', '    ...', '    return a'],
         'policy.py')
    box(45.5, 30, 17, 15, 'white', ec=RULE)
    t(54, 40.8, 'Tests and game', ha='center', fontweight='bold')
    t(54, 36.4, 'host-run tests;\nplayable game\nwith checkpoints', ha='center', fontsize=5.6, color=INK2)
    arrow((20.3, 39.5), (26.2, 39.5))
    arrow((39.3, 39.5), (45.2, 39.5))
    t(23.2, 42.2, 'writes,\nrevises', ha='center', fontsize=5.2, color=INK2)
    t(42.3, 42.2, 'tested,\nplayed', ha='center', fontsize=5.2, color=INK2)
    arrow((54, 29.4), (12, 29.4), color=T_LEARN, rad=-0.2, lw=1.0)
    t(33, 20.2, 'returns, trajectories, game states', ha='center', fontsize=5.6, color=INK2)
    t(33, 22.8, 'revision loop: between candidates', ha='center', fontsize=6.2, color=T_LEARN,
      fontweight='bold')
    t(4, 48.3, '“How you approach this is up to you.”', fontsize=5.8, color=INK2, style='italic')

    # a. Condition ladder
    cols = [(31, 'writes\ncode'), (42, 'host\ntests'), (54, 'shell, game,\ncheckpoints')]
    for x, s in cols:
        t(x, 15.0, s, ha='center', fontsize=5.4, color=INK2, va='bottom')
    rows = [('L0', 'one reply, no tools', (1, 0, 0)), ('L1', 'tested revisions', (1, 1, 0)),
            ('D', 'tests and play', (1, 1, 1))]
    for i, (name, desc, on) in enumerate(rows):
        y = 11.8 - i * 4.0
        t(4.5, y, name, fontweight='bold', fontsize=6.5)
        t(9.5, y, desc, fontsize=5.6, color=INK2)
        for (x, _), flag in zip(cols, on):
            mark(x, y, flag)
    ax.plot([4, 62], [14.4, 14.4], color=RULE, lw=0.5)

    # b. Evaluation: frozen program and game in the in-play loop
    page(70.5, 29, 12.5, 16, ['state:', ' estimates', ' memory', 'act(obs)', '  → action'],
         'policy.py (frozen)')
    box(89.5, 29, 12, 16, 'white', ec=RULE)
    t(95.5, 39.0, 'Game', ha='center', fontweight='bold')
    t(95.5, 35.2, 'JAXtari,\nheld-out\nstarts', ha='center', fontsize=5.6, color=INK2)
    arrow((89.2, 42.5), (83.3, 42.5), color=INK2)
    arrow((83.3, 33.0), (89.2, 33.0), color=INK2)
    t(86.25, 45.0, 'obs', ha='center', fontsize=5.4, color=INK2)
    t(86.25, 30.5, 'action', ha='center', fontsize=5.4, color=INK2)
    t(85.5, 22.6, 'in-play loop: the program\nupdates its own state', ha='center', fontsize=6.2,
      color=T_EVAL, fontweight='bold')
    for i, s in enumerate(['20 fresh starts, unseen in learning', '108k frames (primary), 800k cap',
                           'no model and no tools in the loop',
                           'sticky actions p = 0; 0.05, 0.25 as checks']):
        t(70, 15.4 - i * 3.6, '• ' + s, fontsize=5.6, color=INK)

    # c. Diagnosis: 2 x 2 of world and program
    x0, x1, y0, y1, w, h = 119.5, 131.5, 29.5, 18.5, 10.5, 9
    for (x, y, r) in ((x0, y0, 'R₁'), (x1, y0, 'R₂'), (x0, y1, 'R₃'), (x1, y1, 'R₄')):
        box(x, y, w, h, 'white', ec=RULE, r=0.8)
        t(x + w / 2, y + h / 2, r, ha='center', fontsize=7)
    t(x0 + w / 2, 41.2, 'original\ngame', ha='center', fontsize=5.6, color=INK2)
    t(x1 + w / 2, 41.2, 'modified\ngame', ha='center', fontsize=5.6, color=INK2)
    t(118.6, y0 + h / 2, 'program\nas learned', ha='right', fontsize=5.6, color=INK2)
    t(118.6, y1 + h / 2, 'program\nedited', ha='right', fontsize=5.6, color=INK2)
    t(124.75, 15.0, 'effect of the mechanism under the change:', ha='center', fontsize=5.4, color=INK2)
    t(124.75, 12.0, '(R₂ − R₄) − (R₁ − R₃)', ha='center', fontsize=6.4)
    for i, s in enumerate(['worlds: snow, fast player, unlimited oxygen',
                           'programs: estimate frozen, rule patched',
                           'every cell on the same starts']):
        t(108, 8.0 - i * 2.9, '• ' + s, fontsize=5.4, color=INK)
    save(fig, 'method')
    plt.close(fig)


# --- anatomy of two discovery runs ----------------------------------

LANE_ORDER = [('probe', 'plays the game', BLUE), ('analyse', 'reads trajectories', ORANGE),
              ('edit', 'edits policy.py', AQUA), ('test', 'runs a test', YELLOW)]
ANATOMY_NOTES = {
    'frostbite': [
        (29, 5560, 'door x read from a checkpoint\n(cand. 2→4, three constants):\nseed 0: 160 → 5,560, both game over',
         (14.5, 1300)),
        (71, 190150, 'airmaxv: runtime speed\nestimate (cand. 15)', (38, 380000)),
    ],
    'donkeykong': [
        (71, 21400, 'best before rivet():\n21,400, game over\nafter 2,280 decisions', (36, 300000)),
        (77, 7000, 'rivet() state machine\n(cand. 19): 7,000,\ngame over', (52, 700)),
        (88, 48600, 'cand. 22 on: tests run\nto their decision limit', (90, 2200)),
    ],
}


def fig_anatomy(plt, d) -> None:
    from matplotlib.lines import Line2D
    from matplotlib.patches import Rectangle
    fig = plt.figure(figsize=(7.2, 5.0))
    gs = fig.add_gridspec(3, 2, height_ratios=[2.5, 1.05, 0.85], hspace=0.1, wspace=0.16)
    titles = {'frostbite': ('Frostbite D', '324,509'), 'donkeykong': ('Donkey Kong D', '255,305')}
    for col, g in enumerate(('frostbite', 'donkeykong')):
        a = d['anatomy'][g]
        axr = fig.add_subplot(gs[0, col])
        axl = fig.add_subplot(gs[1, col], sharex=axr)
        axc = fig.add_subplot(gs[2, col], sharex=axr)
        last = max(c['turn'] for c in a['calls'])
        first_edit = min(c['turn'] for c in a['calls'] if 'edit' in c['lanes'])
        for ax in (axr, axl, axc):
            ax.axvspan(0.5, first_edit - 0.5, color=MID, zorder=0, lw=0)
            ax.set_xlim(0.5, last + 0.5)
        # Training-test returns, one mark per episode
        labelled = (None, -99)
        for t in a['tests']:
            for r, n, e in zip(t['returns'], t['decisions'], t['ends']):
                if e == 'natural':
                    axr.scatter(t['turn'], r, s=17, color=BLUE, edgecolor='white', lw=0.6, zorder=3)
                else:
                    axr.scatter(t['turn'], r, s=19, marker='^', facecolor='white', edgecolor=BLUE,
                                lw=0.9, zorder=3)
            limit = max(t['decisions']) // 1000
            if t['ends'][0] != 'natural' and limit >= 10 and labelled != (limit, t['turn'] - 4) \
                    and not (labelled[0] == limit and t['turn'] - labelled[1] < 6):
                labelled = (limit, t['turn'])
                top = math.log10(max(t['returns']) + 1)
                crowded = any(0 < u['turn'] - t['turn'] <= 5
                              and abs(math.log10(max(u['returns']) + 1) - top) < 0.15 for u in a['tests'])
                axr.annotate(f"{limit}k", (t['turn'], max(t['returns'])),
                             xytext=(-4, 0) if crowded else (4, 0), textcoords='offset points',
                             ha='right' if crowded else 'left', va='center', fontsize=5.4, color=INK2)
        symlog(axr, linthresh=100, ticks=(0, 1e2, 1e3, 1e4, 1e5))
        axr.set_ylim(-20 if g == 'donkeykong' else 60, 9e5)
        for x, y, text, xy in ANATOMY_NOTES[g]:
            axr.annotate(text, (x, y), xytext=xy, textcoords='data', fontsize=5.7, color=INK,
                         ha='left', va='center', zorder=4,
                         arrowprops=dict(arrowstyle='-', color=INK2, lw=0.6, shrinkA=1, shrinkB=3))
            for ax in (axl, axc):
                ax.axvline(x, color=RULE, lw=0.6, zorder=0)
        name, score = titles[g]
        head(axr, 'ab'[col], f'{name} · GPT-6.1-sol · held-out {score} at 108k frames',
             dx=-22 if col == 0 else -8)
        axr.tick_params(labelbottom=False)
        if col == 0:
            axr.set_ylabel('training-test return')
            fig.legend(handles=[
                Line2D([], [], ls='none', marker='o', ms=4.2, mfc=BLUE, mec='white', mew=0.5,
                       label='training-test episode ended (game over)'),
                Line2D([], [], ls='none', marker='^', ms=4.4, mfc='white', mec=BLUE, mew=0.9,
                       label='stopped at the test’s decision limit, so the return is a lower bound '
                             '(limits of 10k decisions and more are labelled)')],
                loc='lower center', bbox_to_anchor=(0.5, -0.035), ncol=2, handletextpad=0.3,
                columnspacing=2.0)
        # Activity lanes
        for i, (lane, label, colour) in enumerate(LANE_ORDER):
            y = len(LANE_ORDER) - 1 - i
            for c in a['calls']:
                if lane in c['lanes']:
                    axl.add_patch(Rectangle((c['turn'] - 0.42, y - 0.3), 0.84, 0.6, color=colour, lw=0))
        axl.set_ylim(-0.6, len(LANE_ORDER) - 0.4)
        axl.set_yticks(range(len(LANE_ORDER)))
        axl.set_yticklabels([l for _, l, _ in reversed(LANE_ORDER)] if col == 0 else [])
        axl.grid(False)
        axl.tick_params(left=False, labelbottom=False)
        axl.spines['left'].set_visible(False)
        axr.text(first_edit / 2, 0.015, 'before\ncand. 1', ha='center', va='bottom', fontsize=5.4,
                 color=INK2, transform=axr.get_xaxis_transform())
        # Size of the program under test
        seen, xs, ys = set(), [], []
        locs = {c['k']: c['loc'] for c in a['candidates']}
        for t in a['tests']:
            if t['k'] and t['k'] not in seen:
                seen.add(t['k'])
                xs.append(t['turn'])
                ys.append(locs[t['k']])
        axc.step(xs + [last + 0.5], ys + [ys[-1]], where='post', color=INK, lw=1.0)
        axc.scatter(xs, ys, s=7, color=INK, zorder=3, lw=0)
        axc.set_ylim(0, 260)
        axc.set_yticks([0, 100, 200])
        axc.annotate(f'{ys[-1]} lines, {len(seen)} candidates', (xs[-1], ys[-1]), xytext=(-4, 6),
                     textcoords='offset points', ha='right', fontsize=5.6, color=INK2)
        axc.set_xlabel('learner turn (one tool call each)')
        if col == 0:
            axc.set_ylabel('lines of\npolicy.py')
    save(fig, 'anatomy')
    plt.close(fig)


# --- code stratigraphy --------------------------------------------------

STRATA_NOTES = {
    'frostbite': [(14, 'airmaxv (cand. 15)')],
    'donkeykong': [(18, 'rivet() (cand. 19)')],
    'montezumarevenge': [(6, 'laser phase from skull x (cand. 7)')],
    'asterix': [(11, 'lane DP, speed estimate (cand. 12)')],
}


def fig_strata(plt, d) -> None:
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list('age', [RAMP[700], RAMP[450], RAMP[250]])
    fig, axes = plt.subplots(2, 2, figsize=(7.2, 4.3), gridspec_kw={'hspace': 0.55, 'wspace': 0.75})
    order = [('frostbite', 'Frostbite D'), ('donkeykong', 'Donkey Kong D'),
             ('montezumarevenge', "Montezuma's Revenge D"), ('asterix', 'Asterix L1')]
    for i, (ax, (g, name)) in enumerate(zip(axes.flat, order)):
        s = d['strata'][g]
        rows = s['rows']
        n = len(rows)
        xs = list(range(1, n + 1))
        layers = [[row[c] for row in rows] for c in range(n)]
        colours = [cmap(c / max(1, n - 1)) for c in range(n)]
        ax.stackplot(xs, layers, colors=colours, edgecolor='white', linewidth=0.35, step=None)
        total = [sum(r) for r in rows]
        top = max(total)
        refs = sorted(r['loc'] for r in s['l0'])
        model = MODEL[s['model']]
        if len(refs) > 1:
            lo, hi = refs[0], refs[-1]
            ylim = max(top, hi) * 1.12
            ax.axhspan(lo, hi, color=MID, zorder=0, lw=0)
            ax.text(1.2, hi - (hi - lo) / 2, f'{model} L0, {len(refs)} programs: {lo}–{hi} lines',
                    fontsize=5.8, color=INK2, va='center')
        else:
            ref = refs[0] if g != 'montezumarevenge' else next(
                r['loc'] for r in s['l0'] if r['run'].endswith('20261205-a01'))
            if ref <= top * 1.6:
                ylim = ref * 1.12
                ax.axhline(ref, color=INK2, lw=0.8)
                ax.text(1.2, ref, f'{model} L0: {ref} lines', fontsize=5.8, color=INK2, va='bottom')
            else:
                ylim = top * 1.45
                ax.annotate(f'{model} L0: {ref} lines ↑', (1.2, ylim * 0.97), fontsize=5.8,
                            color=INK2, va='top')
        ax.set_ylim(0, ylim)
        ax.set_xlim(1, n)
        ax.set_xticks([1] + [k for k in range(5, n + 1, 5)] + ([n] if n % 5 else []))
        ax.grid(axis='x', visible=False)
        for k, label in STRATA_NOTES[g]:
            below = sum(rows[-1][:k])
            mid = below + rows[-1][k] / 2
            ax.annotate(label, (n, mid), xytext=(6, 0), textcoords='offset points', fontsize=5.8,
                        va='center', ha='left', annotation_clip=False,
                        arrowprops=dict(arrowstyle='-', color=INK2, lw=0.5, shrinkA=0, shrinkB=0))
        survive = rows[-1][0]
        ax.annotate(f'cand. 1: {survive} of {rows[0][0]} lines kept', (n, survive / 2), xytext=(6, 0),
                    textcoords='offset points', fontsize=5.8, va='center', ha='left',
                    annotation_clip=False,
                    arrowprops=dict(arrowstyle='-', color=INK2, lw=0.5, shrinkA=0, shrinkB=0))
        head(ax, 'abcd'[i], f'{name} · {model}', dx=-20)
        ax.set_xlabel('candidate, in order of creation')
        if i % 2 == 0:
            ax.set_ylabel('lines of policy.py')
    from matplotlib.cm import ScalarMappable
    from matplotlib.colors import Normalize
    cax = fig.add_axes([0.33, -0.035, 0.26, 0.018])
    cb = fig.colorbar(ScalarMappable(norm=Normalize(0, 1), cmap=cmap), cax=cax, orientation='horizontal')
    cb.set_ticks([0, 1])
    cb.set_ticklabels(['first candidate', 'last candidate'])
    cb.outline.set_visible(False)
    cax.tick_params(length=0, labelsize=6)
    cax.set_title('line introduced in', fontsize=6.3, color=INK)
    save(fig, 'strata')
    plt.close(fig)


# --- the laser clock: one measured fact, removed --------------------------------

def crossings(ax, xs, ys, rows, colour, s=16, **kw):
    """A dot where the first laser gate was crossed cleanly, a cross where the player died at it."""
    clean = [r['first_kl_clean'] for r in rows]
    for keep, style in ((True, {'marker': 'o', 'edgecolor': 'white', 'lw': 0.5}),
                        (False, {'marker': 'x', 'lw': 1.0})):
        ax.scatter([x for x, c in zip(xs, clean) if c == keep], [y for y, c in zip(ys, clean) if c == keep],
                   s=s, color=colour, zorder=3, **style, **kw)


def fig_laserclock(plt, d) -> None:
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    L = d['laser']
    fig = plt.figure(figsize=(7.2, 4.4))
    gs = fig.add_gridspec(2, 3, width_ratios=[1.3, 1.0, 1.0], height_ratios=[1.2, 0.8], hspace=0.62,
                          wspace=0.55)
    versions = (('original', BLUE), ('ablated', ORANGE))

    # a. Start delays around one laser period, and whether the first laser gate is crossed.
    ax = fig.add_subplot(gs[:, 0], projection='polar')
    ax.set_theta_zero_location('N')
    ax.set_theta_direction(-1)

    def ang(frames):
        return 2 * math.pi * frames / 128
    ax.bar([ang(15)], [1.32], width=ang(31), bottom=0, color=MID, edgecolor='none', zorder=0)
    for (cond, colour), r in zip(versions, (1.0, 0.72)):
        ax.plot([ang(f) for f in range(129)], [r] * 129, color=RULE, lw=0.5, zorder=1)
        rows = L['cycle'][cond]
        crossings(ax, [ang(row['effective_noop']) for row in rows], [r] * len(rows), rows, colour, s=15)
    works = [row['native_noop'] for row in L['noop']['ablated'] if row['first_kl_clean']]
    ax.plot([ang(f) for f in range(min(works), max(works) + 1)], [0.6] * (max(works) - min(works) + 1),
            color=ORANGE, lw=1.6, solid_capstyle='butt')
    ax.annotate(f'fixed offset\ncrosses only\nfor {min(works)}–{max(works)}', (ang(22), 0.56), xytext=(0, 0),
                textcoords='data', ha='center', va='center', fontsize=5.6, color=INK,
                arrowprops={'arrowstyle': '-', 'color': INK2, 'lw': 0.5, 'shrinkA': 12, 'shrinkB': 1})
    for f in (0, 32, 64, 96):
        ax.text(ang(f), 1.17, str(f), ha='center', va='center', fontsize=5.8, color=INK2)
    ax.set_ylim(0, 1.32)
    ax.set_yticks([])
    ax.set_xticks([])
    ax.grid(False)
    ax.spines['polar'].set_visible(False)
    ax.set_anchor('N')
    head(ax, 'a', 'start delay (frames) on the laser clock', dx=-6)
    ax.legend(handles=[Line2D([], [], ls='none', marker='o', ms=4.2, mfc=BLUE, mec='white', mew=0.5,
                              label='outer ring: offset measured\nfrom the skull (as learned)'),
                       Line2D([], [], ls='none', marker='o', ms=4.2, mfc=ORANGE, mec='white', mew=0.5,
                              label='inner ring: offset fixed at 20'),
                       Line2D([], [], ls='none', marker='o', ms=4.2, mfc=INK2, mec='white', mew=0.5,
                              label='first laser gate crossed'),
                       Line2D([], [], ls='none', marker='x', ms=4.2, mec=INK2, mew=1.0,
                              label='died at it'),
                       Patch(facecolor=MID, edgecolor='none', label='start-up NOOPs of the\nevaluation’s starts, 0–30')],
              loc='upper center', bbox_to_anchor=(0.5, -0.02), ncol=1, handletextpad=0.4)

    # b. The evaluation's start range, 31 delays.
    ax = fig.add_subplot(gs[0, 1])
    for (cond, colour), dx in zip(versions, (-0.15, 0.15)):
        rows = L['noop'][cond]
        crossings(ax, [r['native_noop'] + dx for r in rows], [r['return'] for r in rows], rows, colour, s=10)
    fails = [r['native_noop'] for r in L['noop']['ablated'] if not r['first_kl_clean']]
    ax.annotate(f'fixed at 20: dies at the first\nlaser gate for {min(fails)}–{max(fails)} frames '
                f'({len(fails)} of 31)', (0, 4000), xytext=(-0.5, 22000), fontsize=5.6, color=INK2)
    ax.set_xlim(-1.2, 31.2)
    ax.set_xticks([0, 10, 20, 30])
    ax.set_ylim(-2500, 65000)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(human))
    ax.grid(axis='x', visible=False)
    ax.set_xlabel('start-up NOOP frames')
    ax.set_ylabel('return at 24k frames')
    head(ax, 'b', 'the evaluation’s start range', dx=-26)

    # c. The 20 held-out starts.
    ax = fig.add_subplot(gs[0, 2])
    o, a = L['heldout']['original'], L['heldout']['ablated']
    for u, v in zip(o, a):
        ax.plot([0, 1], [u['return'], v['return']], color=RULE, lw=0.5, zorder=1)
    for x, rows, colour in ((0, o, BLUE), (1, a, ORANGE)):
        crossings(ax, [x + (i - 9.5) * 0.012 for i in range(len(rows))], [r['return'] for r in rows], rows,
                  colour, s=10)
        m = statistics.mean(r['return'] for r in rows)
        ax.plot([x - 0.2, x + 0.2], [m, m], color=INK, lw=1.6, zorder=4, solid_capstyle='butt')
        ax.annotate(f'{m:,.0f}', (x + 0.22, m), xytext=(2, 0), textcoords='offset points', fontsize=5.6,
                    va='center')
    lost = sorted(r['native_noop'] for r in a if not r['first_kl_clean'])
    ax.annotate('NOOP ' + ', '.join(map(str, lost)), (1, 500), xytext=(0.55, 26000), fontsize=5.6,
                color=INK2, ha='center')
    ax.set_xticks([0, 1])
    ax.set_xticklabels(['measured', 'fixed at 20'])
    ax.set_xlim(-0.45, 1.6)
    ax.set_ylim(-5000, 215000)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(human))
    ax.grid(axis='x', visible=False)
    ax.set_ylabel('return at 108k frames')
    head(ax, 'c', 'the 20 held-out starts', dx=-26)

    # d. The two lines.
    ax = fig.add_subplot(gs[1, 1:])
    ax.axis('off')
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.text(0, 10, 'policy.py (83469650ffdc), first in candidate 7 of 18', fontsize=6.2, color=INK2, va='top')
    code(ax, 0.3, 8.5, [('L17  if self.offset is None: self.offset=4*(90-(sk if sk is not None else 85))', BLUE),
                        "L18  phase=(self.offset+o['episode_step']*4)%128",
                        'L151 if phase!=64:return 0'], size=5.4, step=1.25)
    code(ax, 0.3, 4.4, [('L17  self.offset=20                              # ablated', ORANGE)], size=5.4)
    ax.text(0, 2.6, 'sk is the skull’s x at the first decision. The skull walks left 1 px every 4 frames from '
            'x = 90,\nso 4·(90 − sk) recovers the start-up delay to within 3 frames, modulo 128. Before every '
            'laser\nsprint the program waits for phase 64 (L151–160, L261). 20 is the line’s own value for '
            'sk = 85.', fontsize=5.8, va='top', linespacing=1.35)
    head(ax, 'd', 'the measured fact and its ablation', dx=0)
    save(fig, 'laserclock')
    plt.close(fig)


# --- how a runtime estimate enters the decision -------------------------

def paired(ax, groups, colours, seeds_line=RULE, ms=13):
    """groups: list of (x positions, list of per-cell return lists); lines join one start's cells."""
    for xs, cells in groups:
        for vals in zip(*cells):
            ax.plot(xs, vals, color=seeds_line, lw=0.5, zorder=1)
        for x, vals, c in zip(xs, cells, colours):
            ax.scatter([x] * len(vals), vals, s=ms, color=c, edgecolor='white', lw=0.5, zorder=2)
            m = statistics.mean(vals)
            ax.plot([x - 0.22, x + 0.22], [m, m], color=INK, lw=1.6, zorder=3, solid_capstyle='butt')


def fig_estimates(plt, d) -> None:
    p = d['p1']
    fig = plt.figure(figsize=(7.2, 4.6))
    gs = fig.add_gridspec(2, 3, width_ratios=[1.55, 0.85, 1.25], hspace=0.62, wspace=0.42)

    # a. Enduro returns
    ax = fig.add_subplot(gs[0, 0])
    worlds = [('orig', 0.0, 'original game'), ('snow', 3.7, 'snow: steering halved')]
    ctrl = [('init', 'fixed\n2.0', AQUA), ('calib', 'fixed\n5.15', ORANGE), ('adapt', 'adap-\ntive', BLUE)]
    groups = []
    for w, x0, _ in worlds:
        groups.append(([x0 + i for i in range(3)], [p[f'enduro_b_{c}_{w}']['returns'] for c, _, _ in ctrl]))
    paired(ax, groups, [c for _, _, c in ctrl])
    ax.set_xticks([x0 + i for _, x0, _ in worlds for i in range(3)])
    ax.set_xticklabels([l for _ in worlds for _, l, _ in ctrl], fontsize=5.8)
    notes = ['adaptive − fixed 2.0: +630,\nadaptive better on 20/20',
             'adaptive − fixed 5.15: −418,\nfixed better on 17/20']
    for (w, x0, label), note in zip(worlds, notes):
        ax.text(x0 + 1, 1790, label, ha='center', va='top', fontsize=6.3, color=INK)
        ax.text(x0 + 1, 1685, note, ha='center', va='top', fontsize=5.4, color=INK2)
    ax.set_ylim(350, 1800)
    ax.set_yticks([400, 600, 800, 1000, 1200, 1400])
    ax.set_xlim(-0.5, 6.2)
    ax.grid(axis='x', visible=False)
    ax.set_ylabel('return (800k-frame cap)')
    head(ax, 'a', 'Enduro B · DeepSeek · 20 starts per cell', dx=-24)

    # b. Enduro steering estimate
    ax = fig.add_subplot(gs[0, 1])
    for i, w in enumerate(('orig', 'snow')):
        tel = p[f'enduro_b_adapt_{w}']['telemetry']
        ax.scatter([i + (j - 9.5) * 0.022 for j in range(len(tel))], [t['steer_mean'] for t in tel],
                   s=9, color=BLUE, edgecolor='white', lw=0.4, zorder=2)
    ax.axhline(5.15, color=INK2, lw=0.7, zorder=0)
    ax.axhline(5.15 / 2, color=INK2, lw=0.7, zorder=0)
    ax.text(1.42, 5.15, 'dry-road\ncalibration\n5.15', fontsize=5.4, color=INK2, va='center')
    ax.text(1.42, 5.15 / 2, 'half of it:\n2.58', fontsize=5.4, color=INK2, va='center')
    ax.set_xlim(-0.45, 1.4)
    ax.set_ylim(0, 8.4)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(['original', 'snow'])
    ax.grid(axis='x', visible=False)
    ax.set_ylabel('steering estimate (episode mean)')
    head(ax, 'b', 'the estimate tracks snow', dx=-22)

    # c. Enduro code
    ax = fig.add_subplot(gs[0, 2])
    ax.axis('off')
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.text(0, 10, 'policy.py (0d3d6cea18f2)', fontsize=6.2, color=INK2, va='top')
    code(ax, 0.3, 8.6, ['L136  self.steer = 0.75 * self.steer', '            + 0.25 * eff'], size=5.5,
         step=1.05)
    ax.text(0, 6.0, 'used as a divisor of the lane-change cost:', fontsize=6.0, va='top')
    code(ax, 0.3, 4.9, ['L176  tmove = abs(cp - p_c) / self.steer', 'L177  val = min(tmin, CAP_T)',
                        '            - W_MOVE * tmove'], size=5.5, step=1.05)
    ax.text(0, 1.5, 'A lower estimate makes every dodge\nlook costlier (read from code).', fontsize=6.0,
            va='top', color=INK)
    head(ax, 'c', 'where the estimate enters', dx=0)

    # d. Phoenix returns: a four-start pilot and sixteen confirmation starts, 20 paired starts per cell.
    def phoenix(ctrl, world, field):
        cells = [p[f'phoenix_{part}_{ctrl}_{world}'] for part in ('pilot', 'confirm16')]
        return [v for _, v in sorted((s, v) for c in cells for s, v in zip(c['seeds'], c[field]))]

    ax = fig.add_subplot(gs[1, 0])
    worlds = [('orig', 0.0, 'original game'), ('fast', 2.9, 'fast player: speed doubled')]
    ctrl = [('fixed', 'fixed\n4.0', ORANGE), ('adapt', 'adap-\ntive', BLUE)]
    groups = [([x0, x0 + 1], [phoenix(c, w, 'returns') for c, _, _ in ctrl]) for w, x0, _ in worlds]
    paired(ax, groups, [c for _, _, c in ctrl], ms=9)
    r1, r3, r2, r4 = (phoenix(c, w, 'returns') for w in ('orig', 'fast') for c in ('adapt', 'fixed'))
    did = [(b - dd) - (a - c) for a, b, c, dd in zip(r1, r2, r3, r4)]
    ax.set_xticks([x0 + i for _, x0, _ in worlds for i in range(2)])
    ax.set_xticklabels([l for _ in worlds for _, l, _ in ctrl], fontsize=5.8)
    for w, x0, label in worlds:
        ax.text(x0 + 0.5, 92500, label, ha='center', fontsize=6.3, color=INK)
    ax.set_ylim(0, 97000)
    ax.set_xlim(-0.6, 4.5)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(human))
    ax.grid(axis='x', visible=False)
    ax.set_ylabel('return (24k-frame cap)')
    ax.annotate(f'interaction (R₂ − R₄) − (R₁ − R₃):\n{statistics.mean(did):+,.0f}, positive on '
                f'{sum(x > 0 for x in did)}/{len(did)} starts', (-0.45, 4000), fontsize=5.6, ha='left',
                color=INK2)
    head(ax, 'd', 'Phoenix L0 · GPT-6.1-sol · 20 starts per cell', dx=-24)

    # e. Phoenix prediction error
    ax = fig.add_subplot(gs[1, 1])
    for i, w in enumerate(('orig', 'fast')):
        f = [t['mean_pred_err_px'] for t in phoenix('fixed', w, 'telemetry')]
        a = [t['mean_pred_err_px'] for t in phoenix('adapt', w, 'telemetry')]
        x0 = i * 1.6
        for u, v in zip(f, a):
            ax.plot([x0, x0 + 0.7], [u, v], color=RULE, lw=0.4, zorder=1)
        ax.scatter([x0] * len(f), f, s=9, color=ORANGE, edgecolor='white', lw=0.4, zorder=2)
        ax.scatter([x0 + 0.7] * len(a), a, s=9, color=BLUE, edgecolor='white', lw=0.4, zorder=2)
    ax.set_xticks([0, 0.7, 1.6, 2.3])
    ax.set_xticklabels(['fixed', 'adap.', 'fixed', 'adap.'], fontsize=5.8)
    ax.text(0.35, 2.3, 'original', ha='center', fontsize=6.0)
    ax.text(1.95, 2.3, 'fast player', ha='center', fontsize=6.0)
    ax.set_xlim(-0.35, 2.65)
    ax.set_ylim(0, 2.45)
    ax.grid(axis='x', visible=False)
    ax.set_ylabel('one-step prediction error (px)')
    head(ax, 'e', 'tracking improves prediction', dx=-22)

    # f. Phoenix code
    ax = fig.add_subplot(gs[1, 2])
    ax.axis('off')
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.text(0, 10, 'policy.py (502572c63651)', fontsize=6.2, color=INK2, va='top')
    code(ax, 0.3, 8.6, ['L581  self.speed = 0.25 * self.speed', '            + 0.75 * abs(dx)'],
         size=5.5, step=1.05)
    ax.text(0, 6.0, 'used as the step of the planner’s motion model:', fontsize=6.0, va='top')
    code(ax, 0.3, 4.9, ['L343  self._clip(x - self.speed, lo, hi),', 'L344  x,',
                        'L345  self._clip(x + self.speed, lo, hi)'], size=5.5, step=1.05)
    ax.text(0, 1.5, 'The estimate sets which positions the plan\ncan reach at each step of its lookahead.',
            fontsize=6.0, va='top')
    head(ax, 'f', 'where the estimate enters', dx=0)

    from matplotlib.lines import Line2D
    fig.legend(handles=[Line2D([], [], ls='none', marker='o', ms=4.2, mfc=c, mec='white', mew=0.5, label=l)
                        for c, l in ((BLUE, 'estimate updated during play'),
                                     (ORANGE, 'estimate frozen at the calibrated value'),
                                     (AQUA, 'estimate frozen at the initial guess'))]
               + [Line2D([], [], color=INK, lw=1.6, label='mean'),
                  Line2D([], [], color=RULE, lw=0.8, label='one start')],
               loc='lower center', bbox_to_anchor=(0.5, -0.04), ncol=5, handletextpad=0.4,
               columnspacing=1.6)
    save(fig, 'estimates')
    plt.close(fig)


# --- Seaquest, same competence, different rules ------------------------

SEAQUEST_MARKED = {
    'ee5d66ed6b4c': ('leaves the surface only\nwhen oxygen rises (L30)', BLUE, (-10, 2)),
    '0b1224d9035e': ('leaves the surface on\ndepth alone (L56–57)', AQUA, (-10, 2)),
}


def num(v: float) -> str:
    """A return for a label: 1,782 · 172k · 4.87M."""
    a = abs(v)
    if a >= 1e6:
        return f'{v / 1e6:.2f}M'
    if a >= 1e4:
        return f'{v / 1e3:.0f}k'
    return f'{v:,.0f}'


def log_ticks(ax, axis, ticks) -> None:
    from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator
    a = ax.xaxis if axis == 'x' else ax.yaxis
    a.set_major_locator(FixedLocator(ticks))
    a.set_major_formatter(FuncFormatter(human))
    a.set_minor_locator(NullLocator())


def returning_share(cell) -> float:
    return 100 * sum(e['returning_decisions'] for e in cell['telemetry']) / sum(cell['decisions'])


def repair_panel(ax, p, prefix: str, ylabel: bool = False) -> None:
    """One simulator's 2×2: original game | unlimited oxygen; as learned → line 30 patched."""
    x0, x1, x2, x3 = 0.0, 1.15, 2.75, 3.9
    cells = [('orig_base', x0, BLUE), ('fixed_base', x1, ORANGE),
             ('orig_unlim', x2, BLUE), ('fixed_unlim', x3, ORANGE)]
    for (a, xa, _), (b, xb, _) in (cells[:2], cells[2:]):
        for u, v in zip(p[f'{prefix}{a}']['returns'], p[f'{prefix}{b}']['returns']):
            ax.plot([xa, xb], [u, v], color=RULE, lw=0.5, zorder=1)
    for key, x, colour in cells:
        c = p[f'{prefix}{key}']
        r = c['returns']
        jit = [x + (i - 9.5) * 0.012 for i in range(len(r))]
        over = [o == 'game_over' for o in c['outcomes']]
        ax.scatter([j for j, o in zip(jit, over) if o], [v for v, o in zip(r, over) if o], s=11,
                   color=colour, edgecolor='white', lw=0.4, zorder=2)
        ax.scatter([j for j, o in zip(jit, over) if not o], [v for v, o in zip(r, over) if not o], s=11,
                   facecolor='white', edgecolor=colour, lw=0.8, zorder=2)
        ax.plot([x - 0.24, x + 0.24], [statistics.mean(r)] * 2, color=INK, lw=1.6, zorder=3,
                solid_capstyle='butt')
    base = p[f'{prefix}orig_base']['returns']
    ax.annotate(f'mean {num(statistics.mean(base))}', ((x0 + x1) / 2, max(base)), xytext=(0, 3),
                textcoords='offset points', fontsize=5.6, ha='center', va='bottom')
    ax.annotate('returns\nidentical\non 20/20', ((x0 + x1) / 2, min(base)), xytext=(0, -4),
                textcoords='offset points',
                fontsize=5.4, color=INK2, ha='center', va='top')
    m = statistics.mean(p[f'{prefix}orig_unlim']['returns'])
    ax.annotate(num(m), (x2 - 0.27, m), fontsize=5.6, ha='right', va='center')
    m = statistics.mean(p[f'{prefix}fixed_unlim']['returns'])
    ax.annotate(num(m), (x3 + 0.27, m), fontsize=5.6, ha='left', va='center')
    for key, x in (('orig_unlim', x2), ('fixed_unlim', x3)):
        c = p[f'{prefix}{key}']
        ax.annotate(f'{returning_share(c):.1f} %', (x, max(c['returns'])), xytext=(0, 4),
                    textcoords='offset points', fontsize=5.6, color=INK2, ha='center', va='bottom')
    ax.set_yscale('log')
    ax.set_ylim(1e3, 1.5e6)
    log_ticks(ax, 'y', (1e3, 1e4, 1e5, 1e6))
    ax.set_xticks([x0, x1, x2, x3])
    ax.set_xticklabels(['learned', 'patched', 'learned', 'patched'], fontsize=5.5)
    ax.text((x0 + x1) / 2, 1.4e6, 'original game', ha='center', va='top', fontsize=6.3)
    ax.text((x2 + x3) / 2, 1.4e6, 'unlimited oxygen', ha='center', va='top', fontsize=6.3)
    ax.set_xlim(-0.5, 4.95)
    ax.grid(axis='x', visible=False)
    if ylabel:
        ax.set_ylabel('return (108k-frame cap)')


def fig_seaquest(plt, d) -> None:
    from matplotlib.lines import Line2D
    p = d['p1']
    fig = plt.figure(figsize=(7.2, 3.35))
    gs = fig.add_gridspec(2, 3, width_ratios=[1.15, 1.0, 1.0], height_ratios=[1, 0.17], hspace=0.42,
                          wspace=0.36)

    # a. Ten learned policies: original game against unlimited oxygen.
    ax = fig.add_subplot(gs[:, 0])
    ax.set_xscale('log')
    ax.set_yscale('log')
    ax.set_xlim(2e4, 6e5)
    ax.set_ylim(1e3, 1.5e6)
    ax.plot([1e3, 1e7], [1e3, 1e7], color=AXIS, lw=0.8, zorder=0)
    p1, p2 = ax.transData.transform((5e4, 5e4)), ax.transData.transform((5e5, 5e5))
    angle = math.degrees(math.atan2(p2[1] - p1[1], p2[0] - p1[0]))
    ax.text(5.6e5, 5.6e5 * 1.12, 'no change', rotation=angle, rotation_mode='anchor', ha='right',
            va='bottom', fontsize=5.6, color=INK3)
    for s in d['seaquest10']:
        x, y = statistics.mean(s['base']), statistics.mean(s['unlimited'])
        qb, qu = statistics.quantiles(s['base'], n=4), statistics.quantiles(s['unlimited'], n=4)
        ax.plot([qb[0], qb[2]], [y, y], color=RULE, lw=0.6, zorder=1)
        ax.plot([x, x], [qu[0], qu[2]], color=RULE, lw=0.6, zorder=1)
        label, colour, off = SEAQUEST_MARKED.get(s['sha'], (None, INK3, None))
        filled = s['status'] == 'complete'
        ax.scatter([x], [y], s=26 if label else 16, zorder=3, lw=0.5 if filled else 0.9,
                   facecolor=colour if filled else 'white', edgecolor='white' if filled else colour)
        if label:
            ax.annotate(f'{label}\n{num(x)} → {num(y)}', (x, y), xytext=off, textcoords='offset points',
                        fontsize=5.8, ha='right', va='bottom')
        if not filled:
            ax.annotate(f'base evaluation incomplete:\n{len(s["base"])} of 20 episodes', (x, y),
                        xytext=(2.2e4, 2.0e5), fontsize=5.6, color=INK2, ha='left', va='bottom',
                        arrowprops=dict(arrowstyle='-', color=INK3, lw=0.5, shrinkA=1, shrinkB=3))
    log_ticks(ax, 'x', (3e4, 1e5, 3e5))
    log_ticks(ax, 'y', (1e3, 1e4, 1e5, 1e6))
    ax.set_xlabel('return, original game')
    ax.set_ylabel('return, unlimited oxygen')
    head(ax, 'a', 'ten learned policies, 108k-frame cap', dx=-24)

    # b, c. The predicate repair on the simulator the policy learned on, and on jaxtari-v1.
    axb = fig.add_subplot(gs[0, 1])
    repair_panel(axb, p, 'seaquest_jaxatari_', ylabel=True)
    head(axb, 'b', 'one line patched · on jaxatari (learned on)', dx=-24)
    axc = fig.add_subplot(gs[0, 2], sharey=axb)
    repair_panel(axc, p, 'seaquest_')
    axc.tick_params(labelleft=False)
    head(axc, 'c', 'replication · on jaxtari-v1', dx=-8)

    axk = fig.add_subplot(gs[1, 1:])
    axk.axis('off')
    axk.set_xlim(0, 10)
    axk.set_ylim(0, 3)
    code(axk, 0.0, 3.0, [('as learned   if y <= 46 and oxygen > self.last_oxygen:', BLUE),
                         ('L30 patched  if y <= 46 and (oxygen > self.last_oxygen or oxygen >= 64):',
                          ORANGE)], size=5.7, step=0.95)
    axk.text(0.0, 0.85, '% above a cell: share of decisions with the policy’s return-to-surface flag set',
             fontsize=5.6, color=INK2, va='top')
    fig.legend(handles=[
        Line2D([], [], ls='none', marker='o', ms=4.2, mfc=INK2, mec='white', mew=0.5, label='game over (b, c)'),
        Line2D([], [], ls='none', marker='o', ms=4.0, mfc='white', mec=INK2, mew=0.8,
               label='reached the 108k-frame cap (b, c)'),
        Line2D([], [], color=INK, lw=1.6, label='mean'),
        Line2D([], [], color=RULE, lw=0.8, label='one start (b, c); interquartile range (a)')],
        loc='lower center', bbox_to_anchor=(0.5, -0.06), ncol=4, handletextpad=0.4, columnspacing=1.6)
    save(fig, 'seaquest')
    plt.close(fig)


# --- competence and its protocol ----------------------------------------

LADDER_COLOURS = {'l0': RAMP[250], 'l1': RAMP[450], 'd': RAMP[700]}


def cell_value(c):
    """A held-out 108k mean, or the available-case mean of an incomplete evaluation."""
    if c is None or c.get('status') == 'no result':
        return None, False
    if c.get('mean108') is not None:
        return c['mean108'], True
    return c.get('avail108'), False


def fig_competence(plt, d) -> None:
    from matplotlib.lines import Line2D
    from matplotlib.patches import Rectangle
    fig = plt.figure(figsize=(7.2, 5.5))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.15, 1.0], height_ratios=[1.0, 1.1], hspace=0.62, wspace=0.42)

    # a. Same model, one learner per cell: L0 → L1 → D.
    ax = fig.add_subplot(gs[0, 0])
    games = sorted(d['ladder'], key=lambda g: -(cell_value(d['ladder'][g].get('d'))[0] or 0))
    for i, g in enumerate(games):
        cells = d['ladder'][g]
        vals = {k: cell_value(cells.get(k)) for k in ('l0', 'l1', 'd')}
        xs = [v for v, _ in vals.values() if v is not None]
        ax.plot([min(xs), max(xs)], [i, i], color=RULE, lw=0.8, zorder=1)
        for k, (v, complete) in vals.items():
            if v is not None:
                ax.scatter([v], [i], s=24, zorder=3, lw=0.5 if complete else 0.9,
                           facecolor=LADDER_COLOURS[k] if complete else 'white',
                           edgecolor='white' if complete else LADDER_COLOURS[k])
        note = []
        if cells.get('l1', {}).get('status') == 'no result':
            note.append('L1 pending')
        if 'l1' not in cells:
            note.append('no L1 run')
        if cells.get('d', {}).get('status') == 'incomplete':
            note.append(f"D incomplete ({cells['d']['valid108']}/20)")
        if note:
            ax.annotate('; '.join(note), (max(xs), i), xytext=(6, 0), textcoords='offset points',
                        fontsize=5.4, color=INK2, va='center')
    symlog(ax, axis='x', linthresh=100, ticks=(0, 1e2, 1e3, 1e4, 1e5, 1e6))
    ax.set_xlim(-30, 2.5e6)
    ax.set_ylim(len(games) + 0.3, -0.6)
    ax.set_yticks(range(len(games)))
    ax.set_yticklabels([GAME[g] for g in games])
    ax.grid(axis='y', visible=False)
    ax.tick_params(axis='y', length=0)
    ax.set_xlabel('held-out return at 108k frames')
    ax.legend(handles=[Line2D([], [], ls='none', marker='o', ms=4.6, mfc=LADDER_COLOURS[k], mec='white',
                              mew=0.5, label=label)
                       for k, label in (('l0', 'L0'), ('l1', 'L1'), ('d', 'D'))],
              loc='lower right', ncol=3, handletextpad=0.2, columnspacing=0.9)
    head(ax, 'a', 'GPT-6.1-sol, one learner per cell', dx=-70)

    # b. Return against frames played: the 108k score is a rate times a horizon.
    ax = fig.add_subplot(gs[0, 1])
    ratios = {}
    ends = {}
    for g in ('donkeykong', 'montezumarevenge', 'kangaroo', 'frostbite'):
        c = d['ladder'][g]['d']
        eps = list(zip(c['r108'], c['returns'], c['frames'], c['outcomes']))
        for r108, ret, f, outcome in eps:
            xs, ys = ([0, 108000, f], [0, r108, ret]) if f > 108000 else ([0, f], [0, ret])
            ax.plot(xs, ys, color=RAMP[700], lw=0.5, alpha=0.6, zorder=2)
            ax.scatter([f], [ret], s=9, zorder=3, lw=0.6,
                       facecolor=RAMP[700] if outcome == 'game_over' else 'white', edgecolor=RAMP[700])
        late = [(r108, ret, f) for r108, ret, f, _ in eps if f > 108000]
        if g != 'frostbite':
            ratios[g] = (statistics.mean((ret - r108) / (f - 108000) for r108, ret, f in late)
                         / statistics.mean(r108 / 108000 for r108, _, _ in late))
        ends[g] = (statistics.mean(f for _, _, f, _ in eps), statistics.mean(ret for _, ret, _, _ in eps),
                   sum(f <= 108000 for _, _, f, _ in eps))
    x, y, _ = ends['donkeykong']
    ax.annotate('Donkey Kong D\ngame over in round 125', (x, y), xytext=(-7, 0), textcoords='offset points',
                fontsize=5.6, ha='right', va='center')
    for g, name in (('montezumarevenge', "Montezuma's\nRevenge D"), ('kangaroo', 'Kangaroo D')):
        x, y, _ = ends[g]
        ax.annotate(name + '\nat the cap', (x, y), xytext=(7, 0), textcoords='offset points', fontsize=5.6,
                    ha='left', va='center')
    x, y, early = ends['frostbite']
    ax.annotate(f'Frostbite D: {early} of 20\nend before 108k', (x, y), xytext=(125000, 1000000),
                fontsize=5.6, ha='left', va='bottom',
                arrowprops={'arrowstyle': '-', 'color': INK2, 'lw': 0.5, 'shrinkA': 1, 'shrinkB': 4})
    for x, label, dx, ha in ((108000, 'primary score', 10000, 'left'), (800000, 'cap', -10000, 'right')):
        ax.axvline(x, color=INK2, lw=0.6, ls=(0, (2, 2)), zorder=1)
        ax.text(x + dx, 1.55e6, label, fontsize=5.6, color=INK2, ha=ha, va='center')
    short = {'donkeykong': 'Donkey Kong', 'montezumarevenge': "Montezuma's Revenge", 'kangaroo': 'Kangaroo'}
    ax.text(380000, 20000, 'rate after 108k ÷ rate before:\n' + '\n'.join(
        f'{short[g]} {v:.2f}' for g, v in ratios.items()), fontsize=5.6, color=INK2, va='bottom')
    ax.set_xlim(0, 990000)
    ax.set_ylim(0, 1.6e6)
    ax.set_xticks([0, 108000, 400000, 800000])
    ax.xaxis.set_major_formatter(plt.FuncFormatter(human))
    ax.yaxis.set_major_formatter(plt.FuncFormatter(human))
    ax.set_xlabel('frames played')
    ax.set_ylabel('return')
    head(ax, 'b', 'the score grows with the horizon', dx=-26)

    # c. Sticky actions at the ALE standard, p = 0.25, as % of the held-out 108k mean.
    ax = fig.add_subplot(gs[1, 0])
    p = d['p1']
    rows = [(s['game'], s['arm'], s['model'], s['returns'], statistics.mean(s['ref']), None) for s in d['sticky']]
    for g, key in (('donkeykong', 'dk_d'), ('montezumarevenge', 'mr_d')):
        rows.append((g, 'D', 'gpt-6.1-sol', p[f'{key}_sticky025']['returns'],
                     statistics.mean(d['ladder'][g]['d']['r108']), p[f'{key}_sticky005']['returns']))
    rows.sort(key=lambda r: -statistics.mean(r[3]) / r[4])
    for i, (g, arm, model, rets, ref, low) in enumerate(rows):
        colour = BLUE if model == 'gpt-6.1-sol' else ORANGE
        pct = [100 * v / ref for v in rets]
        ax.scatter(pct, [i + (j - 9.5) * 0.018 for j in range(len(pct))], s=7, color=colour,
                   edgecolor='white', lw=0.3, zorder=2)
        m = statistics.mean(pct)
        ax.plot([m, m], [i - 0.3, i + 0.3], color=INK, lw=1.5, zorder=3, solid_capstyle='butt')
        ax.text(1.01, i, f'{m:.1f} %', fontsize=5.8, va='center', ha='left', transform=ax.get_yaxis_transform())
        if low:
            m5 = 100 * statistics.mean(low) / ref
            ax.scatter([m5], [i], s=16, marker='D', facecolor='white', edgecolor=INK, lw=0.7, zorder=4)
            ax.annotate(f'p = 0.05: {m5:.1f} %', (m5, i), xytext=(6, 0), textcoords='offset points',
                        fontsize=5.4, color=INK2, va='center',
                        bbox={'facecolor': 'white', 'edgecolor': 'none', 'pad': 0.6})
    ax.axvline(100, color=INK2, lw=0.7, zorder=1)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([f'{GAME[g]} {arm}' + (' · DeepSeek' if model != 'gpt-6.1-sol' else '')
                        for g, arm, model, *_ in rows])
    ax.set_ylim(len(rows) - 0.4, -0.6)
    ax.set_xlim(-4, 170)
    ax.set_xticks([0, 25, 50, 75, 100, 125, 150])
    ax.grid(axis='y', visible=False)
    ax.tick_params(axis='y', length=0)
    ax.set_xlabel('return at 108k frames, % of the held-out mean at p = 0')
    loops = [i for i, r in enumerate(rows) if r[0] in ('donkeykong', 'montezumarevenge', 'kangaroo')]
    ax.annotate('', (1.12, min(loops) - 0.3), xytext=(1.12, max(loops) + 0.3), xycoords=('axes fraction', 'data'),
                arrowprops={'arrowstyle': '-', 'color': INK2, 'lw': 0.7})
    ax.text(1.14, (min(loops) + max(loops)) / 2, 'cycle\nthrough\ntheir\nscreens', transform=ax.get_yaxis_transform(),
            fontsize=5.6, color=INK2, va='center')
    ax.legend(handles=[Line2D([], [], ls='none', marker='o', ms=3.6, mfc=c, mec='white', mew=0.4, label=l)
                       for c, l in ((BLUE, 'GPT-6.1-sol'), (ORANGE, 'DeepSeek-v4.1-flash'))]
              + [Line2D([], [], color=INK, lw=1.5, label='mean, p = 0.25')],
              loc='upper center', bbox_to_anchor=(0.5, -0.2), ncol=3, handletextpad=0.3, columnspacing=1.2)
    head(ax, 'c', 'sticky actions, p = 0.25, 20 new starts', dx=-70)

    # d. How many different returns twenty starts produce.
    ax = fig.add_subplot(gs[1, 1])
    four = ['kangaroo', 'donkeykong', 'montezumarevenge', 'frostbite']
    for i, g in enumerate(four):
        r = sorted(d['ladder'][g]['d']['r108'])
        groups = []
        for v in r:
            if groups and groups[-1][0] == v:
                groups[-1][1] += 1
            else:
                groups.append([v, 1])
        x = 0.0
        for k, (_, n) in enumerate(groups):
            ax.add_patch(Rectangle((x, i - 0.2), n, 0.4, facecolor=RAMP[450] if k % 2 == 0 else RAMP[250],
                                   edgecolor='white', lw=0.8))
            x += n
        spread = 100 * (r[-1] - r[0]) / statistics.median(r)
        ax.text(0, i - 0.26, f'{GAME[g]} D', fontsize=6.3, va='bottom', ha='left')
        ax.text(0, i + 0.26, f'{len(groups)} distinct return' + ('s' if len(groups) > 1 else '')
                + (f'; range {spread:.1f} % of the median' if spread else '; all identical'),
                fontsize=5.6, va='top', ha='left', color=INK2)
    ax.set_xlim(0, 20)
    ax.set_ylim(len(four) - 0.45, -0.7)
    ax.set_yticks([])
    ax.set_xticks([0, 5, 10, 15, 20])
    ax.set_xlabel('the 20 held-out starts, grouped by identical return')
    ax.grid(visible=False)
    for s in ('left',):
        ax.spines[s].set_visible(False)
    head(ax, 'd', 'effective sample size', dx=-8)
    save(fig, 'competence')
    plt.close(fig)


# --- zero-shot programs -------------------------------------------------

MECHANISMS = [('conditional_rules', 'if-then rules'), ('threat_or_utility_scoring', 'threat/utility'),
              ('persistent_memory', 'memory'), ('finite_state_machine', 'state machine'),
              ('hierarchical_subpolicies', 'sub-policies'), ('open_loop_script', 'open-loop script'),
              ('graph_search', 'graph search'), ('forward_simulation', 'forward sim.'),
              ('online_parameter_estimation', 'online estimate')]
LEVELS = [('memory', 'memory', RAMP[250]), ('state_estimation', 'state estimation', '#519ced'),
          ('system_identification', 'system identification', '#1b64be'),
          ('online_learning', 'outcome-triggered change', RAMP[700])]


def fig_zeroshot(plt, d) -> None:
    from matplotlib.lines import Line2D
    from matplotlib.patches import Rectangle
    fig = plt.figure(figsize=(7.2, 4.4))
    gs = fig.add_gridspec(1, 4, width_ratios=[1.25, 0.42, 1.0, 0.45], wspace=0.08)

    # a. Every L0 policy of both models, by game.
    ax = fig.add_subplot(gs[0])
    by = {}
    for e in d['l0']:
        by.setdefault(e['game'], []).append(e)

    def value(e):
        return e['mean108'] if e['mean108'] is not None else e.get('avail108')
    sol = {g: max((value(e) for e in es if e['model'] == 'sol' and value(e) is not None), default=None)
           for g, es in by.items()}
    games = sorted(by, key=lambda g: -(sol[g] if sol[g] is not None else -1e9))
    for i, g in enumerate(games):
        es = sorted(by[g], key=lambda e: e['run'])
        for group, colour, dy in (([e for e in es if e['model'] == 'sol'], BLUE, -0.17),
                                  ([e for e in es if e['model'] == 'deepseek'], ORANGE, 0.17)):
            for j, e in enumerate(group):
                v = value(e)
                y = i + dy + (j - (len(group) - 1) / 2) * 0.04
                if v is None:
                    ax.scatter([0], [y], s=14, marker='x', color=colour, lw=0.9, zorder=3)
                    ax.annotate('all 20 episodes failed', (0, y), xytext=(-5, 0), textcoords='offset points',
                                fontsize=5.2, color=INK2, va='center', ha='right')
                    continue
                complete = e['status'] == 'complete'
                ax.scatter([v], [y], s=14, zorder=3, lw=0.4 if complete else 0.8,
                           facecolor=colour if complete else 'white',
                           edgecolor='white' if complete else colour)
                if not complete:
                    ax.annotate(f"incomplete: {e['valid108']} of 20 reach 108k", (v, y), xytext=(-6, 0),
                                textcoords='offset points', fontsize=5.2, color=INK2, va='center', ha='right')
        if g == 'asterix':
            v = next(value(e) for e in es if e['model'] == 'sol')
            ax.annotate('4.87M within 800k', (v, i - 0.17), xytext=(0, 2.5), textcoords='offset points',
                        fontsize=5.2, color=INK2, va='bottom', ha='right')
    symlog(ax, axis='x', linthresh=100, ticks=(-1e4, -1e3, 0, 1e2, 1e3, 1e4, 1e5, 1e6))
    ax.set_xlim(-2.5e4, 2e6)
    ax.set_ylim(len(games) - 0.5, -0.75)
    ax.set_yticks(range(len(games)))
    ax.set_yticklabels([GAME[g] for g in games])
    ax.tick_params(axis='y', length=0)
    ax.grid(axis='y', visible=False)
    ax.set_xlabel('held-out return at 108k frames')
    ax.legend(handles=[Line2D([], [], ls='none', marker='o', ms=4.2, mfc=c, mec='white', mew=0.5,
                              label=f'{MODEL[m]} ({sum(e["model"] == m for e in d["l0"])})')
                       for m, c in (('sol', BLUE), ('deepseek', ORANGE))],
              loc='lower left', bbox_to_anchor=(-0.02, 1.0), ncol=2, handletextpad=0.2, columnspacing=1.0)
    head(ax, 'a', '', dx=-70)

    # b. What 24 of them contain, read against the rubric, beside what they score.
    rows = []
    for g in dict.fromkeys(c['game'] for c in d['coded']):
        group = [c for c in d['coded'] if c['game'] == g]
        group.sort(key=lambda c: (c['model'] != 'sol', -(c['mean108'] if c['mean108'] is not None else -1)))
        rows.extend(group)
    axb = fig.add_subplot(gs[2])
    axr = fig.add_subplot(gs[3], sharey=axb)
    n = len(rows)
    levels = {k: colour for k, _, colour in LEVELS}
    for i, c in enumerate(rows):
        present = set(c['mechanisms'])
        for j, (key, _) in enumerate(MECHANISMS):
            axb.add_patch(Rectangle((j + 0.08, i - 0.38), 0.84, 0.76, lw=0,
                                    facecolor=INK2 if key in present else MID))
        axb.add_patch(Rectangle((len(MECHANISMS) + 0.38, i - 0.38), 0.84, 0.76, lw=0,
                                facecolor=levels[c['level']]))
        colour = BLUE if c['model'] == 'sol' else ORANGE
        axb.scatter([-0.45], [i], s=10, color=colour, lw=0, zorder=3)
        v = c['mean108']
        if v is None:
            axr.annotate('not evaluated' if c['status'] is None else 'all 20 failed', (0, i), xytext=(2, 0),
                         textcoords='offset points', fontsize=5.2, color=INK2, va='center')
        else:
            axr.scatter([v], [i], s=12, color=colour, edgecolor='white', lw=0.4, zorder=3)
    previous = None
    for i, c in enumerate(rows):
        if c['game'] != previous:
            if previous is not None:
                for a in (axb, axr):
                    a.axhline(i - 0.5, color=AXIS, lw=0.6)
            axb.annotate(GAME[c['game']], (-0.85, i), ha='right', va='center', fontsize=6.0,
                         annotation_clip=False)
            previous = c['game']
    axb.set_xlim(-0.7, len(MECHANISMS) + 1.3)
    axb.set_ylim(n - 0.5, -0.5)
    axb.set_xticks([j + 0.5 for j in range(len(MECHANISMS))] + [len(MECHANISMS) + 0.8])
    axb.set_xticklabels([label for _, label in MECHANISMS] + ['adaptation level'], rotation=90,
                        fontsize=5.8)
    axb.xaxis.tick_top()
    axb.tick_params(axis='x', length=0, pad=2)
    axb.set_yticks([])
    axb.grid(visible=False)
    for s in axb.spines.values():
        s.set_visible(False)
    symlog(axr, axis='x', linthresh=100, ticks=(0, 1e2, 1e3))
    axr.set_xlim(-15, 5e3)
    axr.tick_params(axis='y', left=False, labelleft=False)
    axr.grid(axis='y', visible=False)
    axr.spines['left'].set_visible(False)
    axr.set_xlabel('return at 108k')
    axb.annotate('b', (0, 1), xycoords='axes fraction', xytext=(-82, 50), textcoords='offset points',
                 fontsize=8.5, fontweight='bold', ha='left', va='bottom')
    axb.annotate('24 L0 programs\nread against\nthe rubric', (0, 1), xycoords='axes fraction', xytext=(-72, 50),
                 textcoords='offset points', fontsize=6.5, ha='left', va='top', color=INK)
    fig.legend(handles=[Rectangle((0, 0), 1, 1, facecolor=INK2, lw=0, label='mechanism present'),
                        Rectangle((0, 0), 1, 1, facecolor=MID, lw=0, label='absent')]
               + [Rectangle((0, 0), 1, 1, facecolor=colour, lw=0, label=label) for _, label, colour in LEVELS],
               loc='lower center', bbox_to_anchor=(0.66, -0.065), ncol=3, handlelength=0.9, handleheight=0.9,
               handletextpad=0.4, columnspacing=1.2)
    save(fig, 'zeroshot')
    plt.close(fig)


# MAIN
FIGURES = [fig_method, fig_zeroshot, fig_anatomy, fig_strata, fig_laserclock, fig_estimates, fig_seaquest,
           fig_competence]


def plot(only: list[str]) -> None:
    plt = setup()
    d = json.loads(DATA.read_text())
    for f in FIGURES:
        if not only or any(o in f.__name__ for o in only):
            f(plt, d)


if __name__ == '__main__':
    if sys.argv[1:2] == ['extract']:
        extract()
    else:
        plot(sys.argv[1:])
