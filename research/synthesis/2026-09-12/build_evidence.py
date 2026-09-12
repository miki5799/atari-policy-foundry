"""Read retained evidence and render figures; never imports or executes a game."""
from pathlib import Path
import hashlib
import json
import os
import statistics
import subprocess

HERE = Path(__file__).resolve().parent
REPO = Path(subprocess.check_output(['git', 'rev-parse', '--show-toplevel'], cwd=HERE, text=True).strip())
os.environ.setdefault('MPLCONFIGDIR', '/private/tmp/atari-synthesis-matplotlib')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

manifest = []
previous_manifest = json.loads((HERE/'sources.json').read_text()) if (HERE/'sources.json').exists() else []
def retain(label, ref, path):
    pinned = next((r for r in previous_manifest if r.get('ref')==ref and r['source_path']==path), None)
    commit = pinned['commit'] if pinned else subprocess.check_output(['git', 'rev-parse', ref], cwd=REPO, text=True).strip()
    raw = subprocess.check_output(['git', 'show', f'{commit}:{path}'], cwd=REPO)
    target = HERE / 'sources' / (label + Path(path).suffix)
    target.parent.mkdir(exist_ok=True)
    target.write_bytes(raw)
    manifest.append(dict(file=str(target.relative_to(HERE)), ref=ref, commit=commit,
                         source_path=path, sha256=hashlib.sha256(raw).hexdigest()))
    return json.loads(raw) if path.endswith('.json') else raw.decode()

retain('project-state', 'main', 'PROJECT_STATE.md')
retain('v4-contract', 'jaxatari-scaffold-v4', 'research/jaxatari/scaffolds/V4.md')
retain('discovery-protocol', 'research/reproducible-discovery-2026-09-07', 'research/discovery/PROTOCOL.md')
retain('v5x-analysis', 'main', 'research/jaxatari/analyses/mspacman-v5x-20260911/REPORT.md')
retain('seaquest-ale', 'validate/seaquest-planner-2026-09-07', 'envs/seaquest/validation_2026-09-07/RESULT.md')

specs = [
 ('v3.0.1', 'mspacman-v3.0.1', 'jaxatari-mspacman-v301-sol-xhigh-20260908-01', 2468.5, 'independent'),
 ('v3.0.2 Fortsetzung', 'mspacman-v3.0.1', 'jaxatari-mspacman-v302-sol-xhigh-cont-20260908-02', 3233.5, 'continuation'),
 ('v4, erste Entdeckung*', 'mspacman-v4', 'jaxatari-mspacman-v4-sol-xhigh-20260908-01', 6565.5, 'posthoc'),
 ('v4, zweite Entdeckung', 'mspacman-v4-replicate-20260911', 'jaxatari-mspacman-v4-sol-xhigh-20260911-02', 6062, 'independent'),
 ('v4.2', 'mspacman-v4.2', 'jaxatari-mspacman-v42-sol-xhigh-20260910-01', 1850.5, 'independent'),
 ('v4.2 Fortsetzung', 'mspacman-v42-cont-20260911', 'jaxatari-mspacman-v42-sol-xhigh-20260911-02-cont', 2378, 'continuation'),
]
rows = []
def aggregate(label, key, result, expected, kind):
    episodes = result['episodes']
    assert len({e['seed'] for e in episodes}) == len(episodes)
    assert all(e['outcome'] == 'game_over' and e['status'] == 'completed' for e in episodes)
    vals = sorted(e['return'] for e in episodes)
    assert len(vals) % 4 == 0
    n = len(vals)
    metrics = dict(n=n, mean=statistics.mean(vals), median=statistics.median(vals),
                   iqm=statistics.mean(vals[n//4:3*n//4]))
    assert abs(metrics['mean']-expected) < 1e-8, (label, metrics)
    for metric, value in metrics.items():
        field = 'completed_returns_' + metric
        if field in result:
            assert abs(result[field]-value) < 1e-8
    rows.append(dict(label=label, source=key, kind=kind, **metrics, returns=vals))

for label, branch, run, expected, kind in specs:
    base = 'research/jaxatari/runs/' + run + '/'
    retain(run, branch, base+'RESULT.md')
    name = ('posthoc-final-evaluation.json' if kind == 'posthoc' else
            'final-evaluation.json' if branch == 'mspacman-v3.0.1' else 'result.json')
    result = retain(run, branch, base+name)
    aggregate(label, run, result, expected, kind)
for version, expected in [('v5.1', 1394.9), ('v5.1.2', 1744.5), ('v5.2', 1517.5)]:
    key = 'mspacman-' + version
    result = retain(key, 'main', f'research/jaxatari/analyses/mspacman-v5x-20260911/{key}/result.json')
    aggregate(version, key, result, expected, 'independent')

for game in ['seaquest', 'frostbite']:
    run = f'jaxatari-{game}-v42-sol-xhigh-20260911-01'
    retain(game+'-v42', game+'-v4.2', 'research/jaxatari/runs/'+run+'/RESULT.md')
    result = retain(game+'-v42', game+'-v4.2', 'research/jaxatari/runs/'+run+'/result.json')
    episodes = result['episodes']
    assert len(episodes)==20 and all(e['outcome']=='game_over' for e in episodes)
    assert statistics.mean(e['return'] for e in episodes)==result['completed_returns_mean']

base = 'research/jaxatari/runs/jaxatari-mspacman-v4-sticky-ablation-20260911/'
retain('sticky-ablation', 'mspacman-v4-sticky-ablation-20260911', base+'RESULT.md')
ablation = retain('sticky-analysis', 'mspacman-v4-sticky-ablation-20260911', base+'analysis.json')

# A local completed record absent from the compact v5 branch archive; narrower audit.
local_root = Path('/Users/mikaelhailu/dev/atari_policy_foundry_mirror/.local/jaxatari/worktrees')
run = 'jaxatari-montezuma-v5-sol-xhigh-20260908-01'
p = local_root / 'montezuma-v5/.local/jaxatari/runs' / run / 'private/result.json'
raw = p.read_bytes()
previous_local = next((r for r in previous_manifest if r['source_path']==str(p)), None)
if previous_local:
    assert hashlib.sha256(raw).hexdigest()==previous_local['sha256'], 'Local evidence changed'
result = json.loads(raw)
assert len(result['episodes'])==100
assert {e['return'] for e in result['episodes']}=={100.0}
assert all(e['outcome']=='game_over' and e['status']=='completed' for e in result['episodes'])
assert len({e['seed'] for e in result['episodes']})==100
(HERE/'sources/montezuma-v5-local-result.json').write_bytes(raw)
manifest.append(dict(file='sources/montezuma-v5-local-result.json', source_path=str(p),
    sha256=hashlib.sha256(raw).hexdigest(), scope='Local result rows checked; no new runtime/policy audit.'))

fmt = lambda x: f'{x:,.1f}'.replace(',', 'X').replace('.', ',').replace('X', '.').removesuffix(',0')
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,
                     'axes.spines.right':False, 'axes.titleweight':'bold'})
fig, ax = plt.subplots(figsize=(11, 7.2))
for i, row in enumerate(rows):
    # Deterministic presentation offsets only; these are not experimental observations.
    y = [i + ((j%7)-3)*.045 for j in range(row['n'])]
    ax.scatter(row['returns'], y, s=17, color='#83929e', alpha=.55, edgecolors='none',
               label='Einzelne finale Episode' if i==0 else None)
    ax.scatter(row['mean'], i, marker='D', s=65, color='#0072B2', zorder=4,
               label='Mittelwert' if i==0 else None)
    ax.scatter(row['median'], i, marker='|', s=210, color='#D55E00', zorder=4,
               label='Median' if i==0 else None)
    ax.text(15100, i, f"{fmt(row['mean'])}  ·  n={row['n']}", va='center', fontsize=10)
ax.set_yticks(range(len(rows)), [r['label'] for r in rows])
ax.invert_yaxis()
ax.set_xlim(-200, 18100)
ax.set_xticks([0,3000,6000,9000,12000,15000])
ax.xaxis.set_major_formatter(FuncFormatter(lambda x,p:fmt(x)))
ax.set_xlabel('Finaler Episodenreturn [Spielpunkte]')
ax.set_ylabel('Entdeckung / kumulative Fortsetzung')
ax.set_title('Ms. Pac-Man: spätere Varianten waren nicht durchgehend stärker', loc='left', pad=35)
ax.text(0,1.025,'260 natürliche Episoden · Gruppiert nach Verfahren, keine zeitliche Lernkurve',transform=ax.transAxes,fontsize=10)
ax.grid(axis='x', alpha=.18)
ax.set_axisbelow(True)
ax.legend(loc='upper center', bbox_to_anchor=(.49,-.14), ncol=3, frameon=False)
fig.text(.025,.025,'* Erstes v4-Finale: separat autorisiert nach STOP-Schemafehler. Unterschiedliche Budgets und Testpanels; kein kausaler Versionsvergleich.',fontsize=9)
fig.subplots_adjust(left=.245,right=.98,top=.85,bottom=.19)
fig.savefig(HERE/'mspacman-ergebnisse.png',dpi=180,facecolor='white')
fig.savefig(HERE/'mspacman-ergebnisse.svg',facecolor='white')
plt.close(fig)

fig, ax = plt.subplots(figsize=(10.5,4.2))
for i,key in enumerate(['v4-first','v4-replicate']):
    r=ablation['paired_bootstrap'][key]
    mean=r['mean_difference']; lo,hi=r['paired_bootstrap_95_percentile_interval']
    ax.errorbar(mean,i,xerr=[[mean-lo],[hi-mean]],fmt='D',color='#0072B2',capsize=6,ms=7,lw=2)
    ax.text(mean,i+.22, f'{fmt(mean)}  [{fmt(lo)}; {fmt(hi)}]',ha='center',fontsize=10)
ax.axvline(0,color='#777777',lw=1,ls='--')
ax.set_yticks([0,1],['Erste v4-Policy','Zweite v4-Policy'])
ax.set_ylim(1.6,-.6)
ax.set_xlim(-1600,1100)
ax.set_xlabel('Mittlere gepaarte Differenz: ohne Sticky Actions minus mit Sticky Actions [Punkte]')
ax.set_title('Starke Policies funktionieren auch ohne Sticky Actions',loc='left',pad=20)
ax.grid(axis='x',alpha=.18)
fig.text(.025,.05,'Je Policy 20 gemeinsame Seeds · 80 natürliche Episoden insgesamt · 95%-Bootstrapintervalle aus dem archivierten Audit\nIntervalle gelten für feste Policies, nicht für die Streuung unabhängiger Entdeckungen; kein Äquivalenznachweis.',fontsize=9)
fig.subplots_adjust(left=.2,right=.97,top=.8,bottom=.31)
fig.savefig(HERE/'sticky-ablation.png',dpi=180,facecolor='white')
fig.savefig(HERE/'sticky-ablation.svg',facecolor='white')
plt.close(fig)
(HERE/'metrics.json').write_text(json.dumps({'mspacman':rows,'ablation':ablation['paired_bootstrap']},indent=2)+'\n')
(HERE/'sources.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps({'mspacman_episodes_checked':sum(r['n'] for r in rows),
 'additional_natural_episodes_checked':140,'source_files':len(manifest),
 'new_game_frames':0,'metrics':[{k:v for k,v in r.items() if k!='returns'} for r in rows]},indent=2))
