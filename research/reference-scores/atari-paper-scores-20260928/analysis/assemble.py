"""Preserve paper observations, join explicit references, and calculate HNS."""
from pathlib import Path
import json, csv, re, itertools, collections, hashlib

BASE=Path(__file__).resolve().parents[1]
def read(p): return json.loads((BASE/p).read_text())
def save(name,rows):
    (BASE/(name+'.json')).write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
    keys=list(dict.fromkeys(k for row in rows for k in row))
    with (BASE/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
def fmt(v): return 'n.v.' if v is None else f'{v:,.2f}'.rstrip('0').rstrip('.')
def norm(g): return g.lower().replace(' ','')
def hns(v,r,h): return 100*(v-r)/(h-r) if all(isinstance(x,(int,float)) for x in (v,r,h)) and h!=r else None
papers=['NUDGE','SCoBots','BlendRL','GRAIL','ESBM']
source=read('nudge_scobots_scores.json')+read('blend_grail_esbm_scores.json')+read('explicit_secondary_scores.json')
refs={x['game']:x for x in read('references/reference_scores_57.json')}
games=sorted({norm(x['game']) for x in source})
HR_URL=read('references/human_random_57.json')[0]['source_url']
DQN_URL=read('references/dqn_dueling_57_noop.json')[0]['source_url']
PPO_URL=read('references/ppo_original_49.json')[0]['source_url']
BLEND='https://arxiv.org/pdf/2410.11689v2'
ESBM='https://arxiv.org/pdf/2606.07127v1'
rows=[]
for i,x in enumerate(source,1):
    g=norm(x['game']); ref=refs.get(g,{})
    metric=x['metric'].replace('episodic raw return','raw_return')
    setting=x.get('environment_variant',x.get('setting',''))
    raw=metric=='raw_return'
    nominal=raw or metric=='episodic_return'
    r,h=ref.get('random'),ref.get('human')
    status='Keine Return-Metrik / keine Umrechnung'
    if metric=='reported_hns_percent':status='Original-HNS im Paper; andere Referenzbasis möglich'
    elif metric=='reported_return_scale_unspecified':status='Reward-Skala unklar; HNS nicht berechnet'
    elif nominal:
        if r is None or h is None:status='Human/Random-Referenzpaar fehlt'
        elif 'JAXAtari' in setting:status='NUR NOMINAL: JAXAtari; ALE-Skala/Protokoll nicht validiert'
        elif x['paper']=='GRAIL':status='NUR NOMINAL: Stage/Reward-Definition abweichend oder unklar'
        elif 'HackAtari' in setting:status='NUR NOMINAL: modifizierte Umgebung'
        else:status='Nachträgliches ALE-HNS; Protokolle nicht notwendigerweise identisch'
    uncertainty='nicht berichtet'
    if x.get('std') is not None:
        uncertainty='SD' if x['paper'] in ('NUDGE','GRAIL','ESBM') else '± berichtet; Statistik nicht separat definiert'
    rows.append(dict(id=f'P{i:03}',paper=x['paper'],paper_version=x['paper_version'],game=g,
        method=x['method'],metric=metric,value=x['mean'],dispersion=x.get('std'),dispersion_type=uncertainty,
        reference_random=r,reference_human=h,hns_common_percent=hns(x['mean'],r,h) if nominal else None,
        hns_dispersion_pp=100*x['std']/abs(h-r) if nominal and x.get('std') is not None and r is not None and h is not None and h!=r else None,
        hns_status=status,setting=setting,location=x.get('location',f"{x.get('table')}, PDF p{x.get('page')}"),
        provenance=x.get('provenance','Siehe Quellen-/Protokollbericht'),source_url=x['source_url'],notes=x.get('notes','')))
rows.sort(key=lambda x:(papers.index(x['paper']),x['game'],x['method'],x['location'],x['metric']))
save('scores_with_hns',rows)

envrows=[]
for g in games:
    r=refs.get(g,{});dqn=r.get('dqn');ppo=r.get('ppo');human=r.get('human');random=r.get('random')
    ds=DQN_URL if dqn is not None else '';ps=PPO_URL if ppo is not None else '';hs=HR_URL if human is not None else ''
    note='DQN: Wang2016 DQN-Vergleichsspalte, no-op; PPO: Schulman2017 letzte100Trainingsepisoden. Kein identisches Testprotokoll.'
    if g=='donkeykong':
        dqn,ppo,human=253.3,2080,7320;ds=ps=hs=BLEND;note='Nur BlendRL Table3 p24; DonkeyKong modifiziert/first stage. Random fehlt; kein berechnetes HNS.'
    elif g=='kingkong':
        dqn,ppo=1638.5,1250;ds=ps=ESBM;note='Nur ESBM Table2 p10; JAXAtari first-level Adapter. Kein Human/Random-Paar.'
    elif not r:note='In den recherchierten Originalreferenzen kein passender DQN/PPO/Human/Random-Wert; kein Wert erfunden.'
    envrows.append(dict(game=g,papers=', '.join(p for p in papers if any(x['game']==g and x['paper']==p for x in rows)),random=random,human=human,dqn=dqn,ppo=ppo,
        dqn_hns_percent=hns(dqn,random,human),ppo_hns_percent=hns(ppo,random,human),dqn_nature=r.get('dqn_nature'),nature_random=r.get('nature_random'),nature_human=r.get('nature_human'),
        dqn_nature_hns_source_percent=r.get('nature_hns_own_pct'),reference_source=hs,dqn_source=ds,ppo_source=ps,notes=note))
save('environment_references',envrows)

def family(m):
    for prefix in ('NUDGE','SCoBots','BlendRL','GRAIL','DQN','PPO','Human','Random'):
        if m.startswith(prefix):return prefix
    return m
groups=collections.defaultdict(list)
for x in rows:
    if x['metric'] in ('raw_return','episodic_return','reported_return_scale_unspecified'):
        groups[x['game'],family(x['method'])].append(x)
# Long-form differing observations: no arbitrary pooling, no means across studies.
differences=[]
for (g,f),items in sorted(groups.items()):
    if len({x['value'] for x in items})<2:continue
    for x in items:
        differences.append(dict(group=f'{g} / {f}',id=x['id'],paper=x['paper'],method=x['method'],value=x['value'],dispersion=x['dispersion'],metric=x['metric'],hns_common_percent=x['hns_common_percent'],setting=x['setting'],location=x['location'],source_url=x['source_url'],warning='Unterschiedliche Varianten/Protokolle; Zahlenunterschied ist kein statistischer Methodenvergleich.'))
save('differing_scores',differences)

coverage=[]
for p in papers:
    sub=[x for x in rows if x['paper']==p]
    coverage.append(dict(paper=p,exact_numeric_records=len(sub),games=', '.join(sorted({x['game'] for x in sub})),raw_return_records=sum(x['metric']=='raw_return' for x in sub),reported_hns_records=sum(x['metric']=='reported_hns_percent' for x in sub),source_url=sub[0]['source_url']))
save('coverage',coverage)

counts=dict(exact_records=len(rows),environments=len(games),human_random_pairs=sum(x['random'] is not None and x['human'] is not None for x in envrows),dqn_assigned=sum(x['dqn'] is not None for x in envrows),ppo_assigned=sum(x['ppo'] is not None for x in envrows),human_assigned=sum(x['human'] is not None for x in envrows),hns_calculated=sum(x['hns_common_percent'] is not None for x in rows),differing_groups=len({x['group'] for x in differences}))
(BASE/'analysis/summary.json').write_text(json.dumps(counts,indent=2)+'\n')

# Simple formula workbook. Ratios are stored numerically and formatted as percent.
refindex={x['game']:i+2 for i,x in enumerate(envrows)}
def form(f,expected=None):return {'formula':f,'expected':expected}
refdata=[]
for i,x in enumerate(envrows,2):
    refdata.append([x['game'],x['random'],x['human'],x['dqn'],x['ppo'],form(f'=(D{i}-B{i})/(C{i}-B{i})',x['dqn_hns_percent']/100) if x['dqn_hns_percent'] is not None else 'n.v.',form(f'=(E{i}-B{i})/(C{i}-B{i})',x['ppo_hns_percent']/100) if x['ppo_hns_percent'] is not None else 'n.v.',x['dqn_nature'],x['nature_random'],x['nature_human'],form(f'=(H{i}-I{i})/(J{i}-I{i})',x['dqn_nature_hns_source_percent']/100) if x['dqn_nature_hns_source_percent'] is not None else 'n.v.',x['papers'],x['reference_source'],x['dqn_source'],x['ppo_source'],x['notes']])
scoredata=[]
for i,x in enumerate(rows,2):
    ri=refindex[x['game']]
    scoredata.append([x['paper'],x['game'],x['method'],x['metric'],x['value'],x['dispersion'],
        form(f"='Referenzen'!B{ri}",x['reference_random']) if x['reference_random'] is not None else 'n.v.',
        form(f"='Referenzen'!C{ri}",x['reference_human']) if x['reference_human'] is not None else 'n.v.',
        form(f'=(E{i}-G{i})/(H{i}-G{i})',x['hns_common_percent']/100) if x['hns_common_percent'] is not None else 'n.v.',
        form(f'=100*F{i}/ABS(H{i}-G{i})',x['hns_dispersion_pp']) if x['hns_dispersion_pp'] is not None else 'n.v.',
        x['hns_status'],x['setting'],x['location'],x['source_url'],x['provenance'],x['notes'],x['dispersion_type'],x['id']])
diffdata=[[x['group'],x['paper'],x['method'],x['value'],x['dispersion'],x['metric'],x['setting'],x['location'],x['source_url'],x['id']] for x in differences]
guide=[['Umfang',f'{len(rows)} exakt berichtete Zahlen / {len(games)} Spiel- und Varianten-IDs.'],['HNS','100 × (Score - Random) / (Human - Random). Keine Kappung bei0/100.'],['Referenzbasis','Human/Random: versioniertes DeepMind dqn_zoo + Agent57; DQN: Wang2016 Table2, PPO: Schulman2017 Table6.'],['Wichtig','HNS in Scores ist nachträglich berechnet. NUR NOMINAL markiert abweichende Simulatoren, Level oder Reward-Protokolle.'],['Original-HNS','metric=reported_hns_percent enthält die gedruckten Prozentwerte. Diese sind nicht durch Neuberechnungen ersetzt.'],['Fehlende Werte','n.v. / leere Quelldaten bedeuten fehlend oder nicht sinnvoll umrechenbar; niemals Nullersatz.'],['Unsicherheit','± wird originalgetreu erhalten. SD nur wo bezeichnet; HNS-Streuung ist linear transformiert, Referenzen als konstant.'],['DQN-Varianten','Referenzen enthält DQN57 plus separate ursprüngliche Nature-DQN49-Werte mit eigenen Human/Random-Referenzen.'],['Donkey Kong','BlendRL-Paper Human7320 vorhanden, Random nicht angegeben. Kein berechnetes HNS mit erfundener Null.'],['King Kong','Eigenständiges Spiel. ESBM lokale JAX-Adapter, keine Umbenennung von Donkey Kong.'],['Diagramme','Nur exakt beschriftete Zahlen extrahiert; unbeschriftete Kurven/Abbildungen in Quellenberichten inventarisiert.'],['Nicht Atari','NUDGE GetOut/3Fishes/Loot ausgeschlossen. QA-/Weltmodell-Genauigkeiten sind keine Atari-Returns.']]
guide += [[x['paper'],f"{x['exact_numeric_records']} Zahlen; {len(x['games'].split(', '))} Spiel-/Varianten-IDs; {x['source_url']}"] for x in coverage]
sheets=[dict(name='Scores',headers=['Paper','Spiel','Methode','Metrik','Berichteter Wert','± berichtet','Random57','Human57','HNS berechnet','HNS ± (pp)','HNS-Einordnung','Protokoll','Fundstelle','Quelle','Herkunft','Anmerkung','Unsicherheitstyp','ID'],rows=scoredata,widths=[13,22,34,25,20,17,16,16,19,19,70,80,45,70,70,95,50,10],formats={str(c):'#,##0.00' for c in [4,5,6,7]}|{'8':'0.00%','9':'0.00" pp"'},preview='A1:K12'),
dict(name='Referenzen',headers=['Spiel','Random57','Human57 / Paper','DQN57 / Paper','PPO49 / Paper','DQN HNS','PPO HNS','Nature-DQN49','Random Nature','Human Nature','Nature-HNS','Berichtet in','Human/Random-Quelle','DQN-Quelle','PPO-Quelle','Protokoll / Lücke'],rows=refdata,widths=[24,16,21,20,20,18,18,19,19,19,18,35,75,60,60,105],formats={str(c):'#,##0.00' for c in [1,2,3,4,7,8,9]}|{'5':'0.00%','6':'0.00%','10':'0.00%'},preview='A1:K12'),
dict(name='Abweichungen',headers=['Spiel / Methodenfamilie','Paper','Variante','Wert','± berichtet','Metrik','Protokoll (nicht gleichsetzen)','Fundstelle','Quelle','Score-ID'],rows=diffdata,widths=[34,14,36,18,18,27,95,45,75,12],formats={'3':'#,##0.00','4':'#,##0.00'},preview='A1:F15'),
dict(name='Lesehilfe',headers=['Thema','Erläuterung'],rows=guide,widths=[25,160],preview='A1:B13')]
(BASE/'analysis/workbook_data.json').write_text(json.dumps({'sheets':sheets},ensure_ascii=False,indent=2)+'\n')

def esc(v):return str(v).replace('|','/').replace('\n',' ')
report=['# Vollständige extrahierte Zahlen','', 'Alle Werte bleiben nach Quelle, Methode, Setting und Metrik getrennt. HNS ist eine nachträgliche Umrechnung mit dem ausgewählten DeepMind/Agent57-Referenzsatz. Bei modifizierten Umgebungen/JAX/unklarer Reward-Skala nur nominal oder nicht berechnet. n.v. ist kein Nullscore.','']
for p in papers:
    report += [f'## {p}','','| Spiel | Methode | Metrik | Wert ± Streuung | HNS % | Einordnung | Fundstelle |','|---|---|---|---:|---:|---|---|']
    for x in rows:
        if x['paper']!=p:continue
        report.append('| '+' | '.join(esc(v) for v in [x['game'],x['method'],x['metric'],fmt(x['value'])+(' ± '+fmt(x['dispersion']) if x['dispersion'] is not None else ''),fmt(x['hns_common_percent']),x['hns_status'],f"[{x['location']}]({x['source_url']})"] )+' |')
    report.append('')
(BASE/'SCORES.md').write_text('\n'.join(report)+'\n')

refmd=['# DQN-, PPO-, Human- und Random-Zuordnung','','DQN57=Wang2016, PPO49=Schulman2017, Human/Random57=DeepMind/Agent57. DonkeyKong und KingKong verwenden ausdrücklich markierte Paper-Fallbacks. Fehlend bedeutet: in den recherchierten Quellen kein passender Wert; kein Nachweis weltweiter Nichtexistenz.','','| Spiel | Random | Human | DQN | PPO | DQN HNS % | PPO HNS % | Hinweis |','|---|---:|---:|---:|---:|---:|---:|---|']
for x in envrows:refmd.append('| '+' | '.join(esc(v) for v in [x['game'],fmt(x['random']),fmt(x['human']),fmt(x['dqn']),fmt(x['ppo']),fmt(x['dqn_hns_percent']),fmt(x['ppo_hns_percent']),x['notes']])+' |')
(BASE/'REFERENZEN.md').write_text('\n'.join(refmd)+'\n')
assert len(rows)==252 and len(games)==47
assert all(x['hns_common_percent'] is None for x in rows if x['metric'].startswith('recovery_') or x['metric']=='goals_per_episode')
assert all(x['hns_common_percent'] is None for x in rows if x['game'] in ('donkeykong','kingkong'))
assert len({x['id'] for x in rows})==len(rows)
print(json.dumps(counts))
