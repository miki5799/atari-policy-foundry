import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
root=Path(__file__).resolve().parent
data=json.loads((root/'TRACE_SUMMARY.json').read_text())
fig,ax=plt.subplots(figsize=(10.4,5.7),layout='constrained')
colors={'free':'#aa4b15','rollout':'#14659b'}
labels={'free':'Freier Learner','rollout':'Nur vollständige Rollouts'}
for arm in ('free','rollout'):
 ev=data[arm]['evaluations'];xs=[e['cumulative_frames_when_feedback_ready']/1e6 for e in ev];ys=[e['return']/1000 for e in ev]
 ax.plot(xs,ys,color=colors[arm],alpha=.35,lw=1.3)
 for guard in (False,True):
  chosen=[e for e in ev if (e['outcome']=='decision_guard')==guard]
  ax.scatter([e['cumulative_frames_when_feedback_ready']/1e6 for e in chosen],[e['return']/1000 for e in chosen],color=colors[arm],marker='s' if guard else 'o',s=38,facecolors='none' if guard else colors[arm],label=labels[arm] if not guard else None,zorder=3)
 selected=next(e for e in ev if 'policy.py' in e['names'])
 ax.scatter(selected['cumulative_frames_when_feedback_ready']/1e6,selected['return']/1000,s=180,facecolors='none',edgecolors=colors[arm],linewidths=1.8,zorder=4)
ax.annotate('Freie Bestversion v12\n346.130, später ausgewählt',xy=(.552926,346.13),xytext=(.35,420),fontsize=9,color=colors['free'],arrowprops={'arrowstyle':'-','color':colors['free']})
ax.annotate('Abfangen schneller Taucher\n298.400 → 549.880',xy=(.815363,549.88),xytext=(.47,570),fontsize=9,color=colors['rollout'],arrowprops={'arrowstyle':'-','color':colors['rollout']})
ax.annotate('Schussausrichtung\n531.610 am Limit; ausgewählt',xy=(.915363,531.61),xytext=(.69,455),fontsize=9,color=colors['rollout'],arrowprops={'arrowstyle':'-','color':colors['rollout']})
ax.set(title='Seaquest: Entwicklung auf Seed 0',xlabel='Bereits abgerechnete Lernframes beim Abschluss des Tests (Millionen)',ylabel='Punkte im Entwicklungstest (Tausend)',xlim=(0,1.02),ylim=(-15,620))
ax.grid(alpha=.18);ax.spines[['top','right']].set_visible(False);ax.legend(loc='upper left',frameon=False)
fig.supxlabel('Je ein Learner pro Bedingung. Kreise: Game-over; Quadrate: Frame-Limit; Ring: ausgewählte Policy.\nEntwicklungshorizonte: frei variabel, Rollouts 100.000 native Frames. Keine neuen Simulationen.',fontsize=8.5)
fig.savefig(root/'development_curve.png',dpi=150)
