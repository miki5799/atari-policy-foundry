"""Three descriptive Matplotlib figures from committed transfer evidence only.

No environment execution, trace replays, new observations or game frames.
Run with a Python environment containing matplotlib and numpy.
"""
from pathlib import Path
import hashlib
import json
import platform
import os
import tempfile
cache=Path(tempfile.gettempdir()) / "kangaroo-transfer-figure-cache"
cache.mkdir(exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR",str(cache))
os.environ.setdefault("XDG_CACHE_HOME",str(cache / "xdg"))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
from matplotlib.lines import Line2D
from matplotlib.ticker import FixedLocator, FixedFormatter
import numpy as np

OUT = Path(__file__).resolve().parent
SOURCE = OUT.parent / 'RESULTS.json'
DATA = json.loads(SOURCE.read_text())
POLICIES = ['free', 'rollout', 'a32', 'v412']
NAMES = {'free':'Free', 'rollout':'Rollout', 'a32':'A3.2', 'v412':'v4.1.2'}
COLORS = {'free':'#2471A3', 'rollout':'#D47914', 'a32':'#178578', 'v412':'#8A5A9B'}
CONDITIONS = ['base', 'center_ladders', 'invert_ladders', 'four_ladders',
              'spawn_on_second_floor', 'high_thrown_coconuts', 'no_thrown_coconut']
LABELS = {'base':'Base control', 'center_ladders':'Centered ladders',
          'invert_ladders':'Inverted ladders', 'four_ladders':'Four ladders',
          'spawn_on_second_floor':'Changed player spawn',
          'high_thrown_coconuts':'Raised thrown coconuts',
          'no_thrown_coconut':'No thrown coconuts'}
ROWS = {(r['condition'],r['policy']):r for r in DATA['rows']}
assert len(ROWS)==28
assert all(r['status']=='completed' for r in ROWS.values())
BASE = {p:ROWS['base',p]['return'] for p in POLICIES}
BG = '#FFFFFF'
INK = '#1C2B36'
MUTED = '#536571'
GRID = '#DCE3E8'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'text.color':INK,
                     'axes.labelcolor':INK,'xtick.color':MUTED,'ytick.color':INK,
                     'axes.edgecolor':GRID,'axes.spines.top':False,'axes.spines.right':False,
                     'figure.facecolor':BG,'axes.facecolor':BG,'svg.fonttype':'none',
                     'savefig.facecolor':BG})
ARTIFACTS=[]


def heading(fig,title,subtitle):
    fig.text(.045,.965,title,fontsize=19,weight='bold',va='top')
    fig.text(.045,.918,subtitle,fontsize=11,color=MUTED,va='top')


def save(fig,stem,caption):
    for ext in ('png','svg'):
        p=OUT/(stem+'.'+ext)
        fig.savefig(p,dpi=190,metadata={'Creator':'Matplotlib; retained Kangaroo transfer results'})
        ARTIFACTS.append({'path':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
    plt.close(fig)
    return {'stem':stem,'caption':caption}


# 1. Normalize within policy: preserve zeros and distinguish tiny returns with labels.
mods=CONDITIONS[1:]
retention=np.array([[100*ROWS[c,p]['return']/BASE[p] for p in POLICIES] for c in mods])
assert np.allclose(retention,np.array([[100*ROWS[c,p]['return_relative_to_base'] for p in POLICIES] for c in mods]))
fig=plt.figure(figsize=(11.6,7.8))
heading(fig,'Transfer depends on which part of the world changes',
        'Return retained relative to each policy’s own base control · same 800K native-frame cap')
ax=fig.add_axes([.255,.205,.605,.62]);cax=fig.add_axes([.89,.205,.02,.62])
norm=Normalize(0,115)
im=ax.imshow(retention,cmap='YlGnBu',norm=norm,aspect='auto')
ax.set_xticks(range(4),[NAMES[p]+'\nbase '+f'{BASE[p]:,.0f}' for p in POLICIES],fontsize=11)
ax.tick_params(axis='x',top=True,labeltop=True,bottom=False,labelbottom=False,length=0,pad=12)
ax.set_yticks(range(6),[LABELS[c] for c in mods]);ax.tick_params(axis='y',length=0,pad=12)
for i,c in enumerate(mods):
    for j,p in enumerate(POLICIES):
        v=retention[i,j]
        label='0%' if v==0 else (f'{v:.2f}%' if v<1 else f'{v:.1f}%' if v!=100 else '100%')
        ax.text(j,i,label,ha='center',va='center',weight='bold',fontsize=14,
                color='white' if v>=65 else INK)
ax.set_xticks(np.arange(-.5,4,1),minor=True);ax.set_yticks(np.arange(-.5,6,1),minor=True)
ax.grid(which='minor',color='white',linewidth=2);ax.tick_params(which='minor',length=0)
ax.axhline(3.5,color=INK,lw=1.4)
for spine in ax.spines.values():spine.set_visible(False)
cb=fig.colorbar(im,cax=cax,ticks=[0,25,50,75,100,115]);cb.set_label('% of own base return',labelpad=9)
cb.ax.axhline(100,color='#FFFFFF',lw=1.5);cb.outline.set_visible(False)
fig.text(.045,.125,'Extra ladder: only Free retains progression. Raised coconuts: Free collapses; the other three retain base returns.',fontsize=11,weight='bold')
fig.text(.045,.075,'One deterministic trajectory per cell; no uncertainty estimate or pooled mod average.\nEarly game-over ends accumulation; these percentages are not scores per elapsed frame. Mod solvability was not independently established.',fontsize=9.5,color=MUTED,linespacing=1.5)
cap1=save(fig,'01_score_retention',
 'Score retention is mod return / the same frozen policy’s base return at the matched 800K cap. A linear 0–115% scale retains true zeros; numeric labels resolve sub-1% scores. The upper four rows change layout or spawn, the lower two change thrown hazards. Each cell is one deterministic trajectory, not a population mean.')


# 2. Duration and progression together distinguish early failure from capped stalling.
fig=plt.figure(figsize=(12.6,9.4))
heading(fig,'Reaching the frame cap does not imply successful play',
        'Read each policy’s elapsed frames and completed layout transitions on the same row')
left=fig.add_axes([.22,.235,.335,.59]);right=fig.add_axes([.625,.235,.32,.59],sharey=left)
offsets=dict(zip(POLICIES,[-.255,-.085,.085,.255]))
for ax in (left,right):
    ax.set_ylim(6.52,-.58)
    for k in range(7):
        if k%2==0:ax.axhspan(k-.48,k+.48,color='#F3F6F8',zorder=0)
    for y in (.5,4.5):ax.axhline(y,color=GRID,lw=1)
    ax.spines['left'].set_visible(False)
    ax.tick_params(axis='y',length=0)
left.set_yticks(range(7),[LABELS[c] for c in CONDITIONS]);left.tick_params(axis='y',pad=10)
right.tick_params(axis='y',labelleft=False)
left.set_xscale('log');left.set_xlim(1700,1450000)
left.xaxis.set_major_locator(FixedLocator([2000,10000,100000,800000]))
left.xaxis.set_major_formatter(FixedFormatter(['2K','10K','100K','800K']))
left.minorticks_off();left.set_xlabel('Native frames elapsed · logarithmic scale',labelpad=12)
left.axvline(800000,color=MUTED,lw=1,ls=(0,(3,3)),zorder=1)
left.set_title('Episode duration',loc='left',pad=18,fontsize=13,weight='bold')
right.set_title('Completed layout transitions',loc='left',pad=18,fontsize=13,weight='bold')
right.set_xlim(-20,680);right.set_xticks([0,200,400,600]);right.set_xlabel('Changes in recorded current level',labelpad=12)
right.grid(axis='x',color=GRID,lw=.6,zorder=0)
for i,c in enumerate(CONDITIONS):
    for p in POLICIES:
        r=ROWS[c,p];y=i+offsets[p];n=r['native_frames'];progress=r['completed_layout_transitions']
        marker='>' if r['end']=='horizon' else 'o'
        left.scatter(n,y,s=43,c=COLORS[p],marker=marker,zorder=4)
        label='800K' if n==800000 else f'{n/1000:.2f}K'
        left.text(n*1.1,y,label,fontsize=8.7,va='center',color=COLORS[p])
        right.scatter(progress,y,s=39,c=COLORS[p],marker=marker,zorder=4)
        right.text(progress+15,y,str(progress),fontsize=8.8,va='center',color=COLORS[p])
        if r['end']=='horizon' and progress==0:
            for ax,x in ((left,n),(right,progress)):
                ax.scatter(x,y,s=104,facecolors='none',edgecolors='#B33242',linewidths=1.25,zorder=5)
policy_handles=[Line2D([],[],marker='s',color='none',markerfacecolor=COLORS[p],markeredgecolor='none',markersize=8,label=NAMES[p]) for p in POLICIES]
fig.legend(handles=policy_handles,loc='upper left',bbox_to_anchor=(.215,.895),ncol=4,frameon=False,columnspacing=2)
end_handles=[Line2D([],[],marker='o',color=MUTED,ls='none',label='Natural game-over'),
             Line2D([],[],marker='>',color=MUTED,ls='none',label='800K cap'),
             Line2D([],[],marker='o',markerfacecolor='none',markeredgecolor='#B33242',ls='none',markersize=9,label='Cap reached, zero transitions')]
fig.legend(handles=end_handles,loc='lower left',bbox_to_anchor=(.215,.135),ncol=3,frameon=False,fontsize=10,columnspacing=1.6)
fig.text(.045,.105,'Three capped stalls: Free / inverted ladders; Rollout and v4.1.2 / four ladders.',fontsize=11,weight='bold')
fig.text(.045,.065,'Those trajectories repeatedly lose lives without terminating under the pinned runtime’s done rule.\nProgression uses recorded level changes: the raw rescue-event counter is invalid under repeat-four sampling.',fontsize=9.5,color=MUTED,linespacing=1.5)
cap2=save(fig,'02_duration_and_progression',
 'Paired panels preserve policy-condition identity and distinguish natural early endings from capped episodes. Duration uses a logarithmic axis to resolve ~2K–10K endings against the 800K cap; transition counts use a linear axis including zero. Red outlines identify three zero-progress capped trajectories. A capped trajectory is not evidence of survival; the pinned termination rule can permit repeated life decrements.')


# 3. Input divergence versus observed action divergence, rather than inferred hazard reasoning.
fig=plt.figure(figsize=(12.8,6.6))
heading(fig,'Changed hazard observations often leave actions unchanged',
        'Seven of eight hazard transfers repeat all 200,000 base actions; Free / raised coconuts diverges')
axes=[fig.add_axes([.115,.30,.385,.51]),fig.add_axes([.58,.30,.385,.51])]
for ax,c in zip(axes,['high_thrown_coconuts','no_thrown_coconut']):
    ax.set_title(LABELS[c],loc='left',pad=17,fontsize=13,weight='bold')
    ax.set_xscale('log');ax.set_xlim(.8,360000);ax.set_ylim(3.55,-.65)
    ax.set_yticks(range(4),[NAMES[p] for p in POLICIES]);ax.tick_params(axis='y',length=0,pad=9)
    ax.xaxis.set_major_locator(FixedLocator([1,181,1000,10000,200000]))
    ax.xaxis.set_major_formatter(FixedFormatter(['1','181','1K','10K','200K']))
    ax.minorticks_off();ax.set_xlabel('Policy decision · logarithmic scale',labelpad=11)
    ax.spines['left'].set_visible(False)
    ax.axvline(181,color='#6C8997',lw=1,ls=(0,(3,3)))
    ax.text(181,-.54,'input differs',fontsize=9,color=MUTED,ha='center',va='bottom')
    for i,p in enumerate(POLICIES):
        r=ROWS[c,p];d=r['action_comparison_with_base'];first=d['first_difference_decision'];end=r['decisions']
        obs=r['observed_object_difference']
        assert obs['first_difference_decision']==181 and obs['same_action_prefix']
        ax.hlines(i,1,first if first else end,color=COLORS[p],lw=2.5,zorder=2)
        ax.scatter(181,i,s=40,c='white',edgecolors='#536F7D',zorder=4,linewidths=1.3)
        if first is not None:
            ax.hlines(i,first,end,color=MUTED,lw=1.5,ls=(0,(3,2)))
            ax.scatter(first,i,marker='D',s=43,c='#B33242',zorder=4)
            ax.text(first,i-.17,'actions differ: '+str(first),fontsize=9,color='#B33242',ha='left',va='bottom')
            ax.scatter(end,i,s=36,c=COLORS[p],marker='o',zorder=4)
            ax.text(end,i+.22,'game-over: '+f'{end:,}',fontsize=9,color=MUTED,ha='left',va='top')
        else:
            assert d.get('identical_full_action_sequence') and end==200000
            ax.scatter(end,i,s=52,c=COLORS[p],marker='>',zorder=4)
            ax.text(end*.87,i-.14,'all 200K actions identical',fontsize=9,color=COLORS[p],ha='right',va='bottom')
fig.text(.045,.185,'Observed input change at decision 181: raised projectile coordinates, or absence of the thrown-coconut object.',fontsize=10.5,weight='bold',va='top')
fig.text(.045,.115,'Solid lines: actions match the base sequence up to that decision. Dashed segment: after the first different action.\nIdentical sequences establish invariance to these tested changes, not universal neglect of hazard objects.\nFree’s later action divergence does not by itself establish a direct response to projectile height.',fontsize=9.5,color=MUTED,linespacing=1.6,va='top')
cap3=save(fig,'03_hazard_input_and_actions',
 'Recorded public observations first differ at decision 181 in all eight hazard transfers. Seven transfers nevertheless reproduce all 200K base actions. Free with raised coconuts first changes action at decision 725 and reaches natural game-over at decision 2,494. Solid segments show a matching action prefix; the dashed segment begins at the first divergent action. This is observed action invariance, not an attribution of internal policy reasoning.')

captions=[cap1,cap2,cap3]
manifest={'input':'../RESULTS.json','input_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
          'plot_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'matplotlib':matplotlib.__version__,'numpy':np.__version__,'python':platform.python_version(),
          'figures':captions,'exports':ARTIFACTS,'new_game_frames':0,'new_model_calls':0,
          'scope':'Descriptive figures from 28 retained single deterministic trajectories; no new evaluation or uncertainty estimation.'}
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
readme=['# Kangaroo transfer figures','', 'Generated with Matplotlib from the committed four-policy RESULTS.json. PNG exports are for viewing; SVG exports retain editable vector text. No new game execution or policy changes.','']
for c in captions:
    readme += [f"## {c['stem']}",'',f"[PNG]({c['stem']}.png) · [SVG]({c['stem']}.svg)",'',c['caption'],'']
readme += ['## Reproduction','', '`python plot_results.py` with matplotlib and numpy. `manifest.json` records input/script/export hashes and library versions. No environment package is needed.','', 'Do not add confidence intervals or interpret policy labels as independently replicated training regimes. Mod difficulty and solvability are not separated from transfer brittleness.']
(OUT/'README.md').write_text('\n'.join(readme)+'\n')
print(json.dumps({'figures':len(captions),'exports':len(ARTIFACTS),'input_sha256':manifest['input_sha256']}))
