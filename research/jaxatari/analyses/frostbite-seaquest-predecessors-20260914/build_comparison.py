from pathlib import Path
import subprocess,json,hashlib,statistics
ROOT=Path('/Users/mikaelhailu/.codex/worktrees/71f3/atari_policy_foundry_mirror')
OUT=Path('/private/tmp/v42-predecessors')
OUT.mkdir(exist_ok=True)
(OUT/'sources').mkdir(exist_ok=True)
runs=[
 ('frostbite-original','Frostbite','Ursprünglicher JAX-Run','964df03','research/jaxatari/runs/jaxatari-frostbite-sol-high-20260907-01/completed/result.json'),
 ('frostbite-v2','Frostbite','v2','037011b','research/jaxatari/runs/jaxatari-v2-frostbite-sol-high-20260907-01/completed/result.json'),
 ('frostbite-v3','Frostbite','v3','bf0aabb','research/jaxatari/runs/jaxatari-frostbite-v3-sol-high-20260907-01/completed/result.json'),
 ('frostbite-v4','Frostbite','v4, post hoc','a779a5e','research/jaxatari/runs/jaxatari-frostbite-v4-sol-high-20260908-01/posthoc-final-evaluation.json'),
 ('frostbite-v42','Frostbite','v4.2','2f9aa02','research/jaxatari/runs/jaxatari-frostbite-v42-sol-xhigh-20260911-01/result.json'),
 ('seaquest-original','Seaquest','Ursprünglicher JAX-Run','f8a98e1','research/jaxatari/learning_2026-09-07/completed/result.json'),
 ('seaquest-v42','Seaquest','v4.2','b665953','research/jaxatari/runs/jaxatari-seaquest-v42-sol-xhigh-20260911-01/result.json')]
refs={'Frostbite':(65.2,4334.7),'Seaquest':(68.4,42054.7)}
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT)
def iqm(values):
 a=sorted(values);n=len(a);lo=n*.25;hi=n*.75
 return sum(v*max(0,min(i+1,hi)-max(i,lo)) for i,v in enumerate(a))/(hi-lo)
def hns(x,game):
 r,h=refs[game];return 100*(x-r)/(h-r)
def metrics(values,game):
 return {k:{'points':v,'hns_percent':hns(v,game)} for k,v in {'mean':statistics.mean(values),'median':statistics.median(values),'iqm':iqm(values)}.items()}
rows=[]
for ident,game,label,ref,path in runs:
 raw=git('show',ref+':'+path);j=json.loads(raw);eps=j['episodes'];assert len(eps)==20
 natural=[e for e in eps if e['outcome']=='game_over' and e['status']=='completed']
 vals=[e['return'] for e in natural]
 row={'id':ident,'game':game,'label':label,'source_commit':git('rev-parse',ref).decode().strip(),'source_path':path,'source_sha256':hashlib.sha256(raw).hexdigest(),'n':len(eps),'natural_n':len(natural),'censored':[e for e in eps if e not in natural],'natural_metrics':metrics(vals,game),'all_record_metrics':metrics([e['return'] for e in eps],game)}
 for key in ['mean','median','iqm']:
  old=j.get('completed_returns_'+key)
  if old is not None:assert abs(old-row['all_record_metrics'][key]['points'])<1e-6
 (OUT/'sources'/f'{ident}.json').write_bytes(raw)
 rows.append(row)
for row in rows:print(row['id'],json.dumps(row['natural_metrics']), 'natural',row['natural_n'])
for game in refs:
 new=next(r for r in rows if r['id']==game.lower()+'-v42')
 for old in [r for r in rows if r['game']==game and r!=new]:
  a=old['natural_metrics']['mean'];b=new['natural_metrics']['mean'];print('delta',old['id'],(b['points']/a['points']-1)*100,b['hns_percent']-a['hns_percent'])
(OUT/'metrics.json').write_text(json.dumps({'scope':'Read-only reaggregation; 140 retained final records, 139 natural and one guard. No new evaluations or full runtime audit.','reference_source':'https://github.com/google-deepmind/dqn_zoo/blob/master/dqn_zoo/atari_data.py','reference_baselines':refs,'iqm_definition':'Fractionally weighted central 50 percent of ordered empirical observations.','runs':rows},indent=2)+'\n')
extra=[
 ('seaquest-original-contract.md','f8a98e1','research/jaxatari/learning_2026-09-07/CONTRACT.md'),
 ('seaquest-original-status.json','f8a98e1','research/jaxatari/learning_2026-09-07/completed/status.json'),
 ('frostbite-original-report.md','964df03','research/jaxatari/runs/jaxatari-frostbite-sol-high-20260907-01/RESULT.md'),
 ('frostbite-v2-report.md','037011b','research/jaxatari/runs/jaxatari-v2-frostbite-sol-high-20260907-01/RESULT.md'),
 ('frostbite-v3-report.md','bf0aabb','research/jaxatari/runs/jaxatari-frostbite-v3-sol-high-20260907-01/RESULT.md'),
 ('frostbite-v3-continuation-report.md','391158b','research/jaxatari/runs/jaxatari-frostbite-v3-sol-high-20260907-02-continuation/RESULT.md'),
 ('frostbite-v4-report.md','a779a5e','research/jaxatari/runs/jaxatari-frostbite-v4-sol-high-20260908-01/RESULT.md'),
 ('frostbite-v42-report.md','2f9aa02','research/jaxatari/runs/jaxatari-frostbite-v42-sol-xhigh-20260911-01/RESULT.md'),
 ('seaquest-v42-report.md','b665953','research/jaxatari/runs/jaxatari-seaquest-v42-sol-xhigh-20260911-01/RESULT.md')]
manifest=[]
for name,ref,path in extra:
 raw=git('show',ref+':'+path);(OUT/'sources'/name).write_bytes(raw)
 manifest.append({'file':'sources/'+name,'commit':git('rev-parse',ref).decode().strip(),'path':path,'sha256':hashlib.sha256(raw).hexdigest()})
(OUT/'sources.json').write_text(json.dumps(manifest,indent=2)+'\n')
def num(x):return f'{x:,.2f}'.replace(',','~').replace('.',',').replace('~','.')
def cell(m):return f"{num(m['points'])} / {num(m['hns_percent'])}%"
lines=['# Frostbite und Seaquest: v4.2 gegenüber belegten JAX-Vorläufern','', 'Stand: 14. September 2026. Vergleich vorhandener Resultate; keine neuen Spiele, Lernläufe oder Evaluierungen.','', '**Frostbite v4.2 übertrifft alle hier belegten JAX-Vorläufer; Seaquest v4.2 fällt deutlich hinter seinen ursprünglichen JAX-Lauf zurück.** Die Versionsabdeckung ist lückenhaft. Es handelt sich um verschiedene Lernläufe, nicht um einen fortlaufenden gemeinsamen Lernverlauf.','', '## Finale Resultate','', 'Jede Kennzahl ist als **Punkte / HNS** angegeben. Nur natürlich beendete Episoden gehen in die Haupttabelle ein.','', '| Spiel | Lauf | Natürliche / alle Episoden | Mittelwert | Median | IQM |','|---|---|---:|---:|---:|---:|']
for r in rows:
 m=r['natural_metrics'];lines.append(f"| {r['game']} | [{r['label']}](sources/{r['id']}.json) | {r['natural_n']} / {r['n']} | {cell(m['mean'])} | {cell(m['median'])} | {cell(m['iqm'])} |")
lines+=['','## Veränderung des Mittelwerts gegenüber v4.2','', '| Vergleich | Veränderung der Punkte | Veränderung HNS |','|---|---:|---:|']
for game in refs:
 new=next(r for r in rows if r['id']==game.lower()+'-v42')
 for old in [r for r in rows if r['game']==game and r!=new]:
  a=old['natural_metrics']['mean'];b=new['natural_metrics']['mean'];lines.append(f"| {game}: {old['label']} → v4.2 | {num((b['points']/a['points']-1)*100)}% | {num(b['hns_percent']-a['hns_percent'])} Prozentpunkte |")
lines+=['','## Einordnung und fehlende Abdeckung','',
'Frostbite: Der ursprüngliche Lauf wurde nach einem vollen Datenträger mit der eigenen Historie fortgesetzt. v2 war frisch, hatte aber nur 30 Minuten / 500.000 Frames Budget. v3 wurde auf Nutzerwunsch nach 35m07s beendet. Seine anschließende kumulative Fortsetzung hat kein Finalpanel: der Entwicklungs-Mittelwert 3.645 Punkte / HNS 83,84% (acht natürliche Episoden) ist kein weiteres Finalergebnis. Für v3.0.1, v3.0.2 und v4.1 wurde in den geprüften Frostbite-Aufzeichnungen kein separater abgeschlossener Finalrun gefunden. Der vorhandene Frostbite-v5-Branch enthält kein belegtes Finalresultat und wird nicht als Nullscore dargestellt.',
'',
'Frostbite v4: Die ursprüngliche STOP-Prüfung scheiterte am nicht veröffentlichten exakten Schema. Erst eine ausdrücklich autorisierte mechanische Zertifikatskorrektur ermöglichte die nachträgliche Evaluierung der unveränderten Policy. 19 Episoden endeten natürlich; eine erreichte den Guard mit 5.670 Punkten / HNS 131,28%. Der historische Mittelwert über alle 20 Records lautet 3.801,5 Punkte / HNS 87,51% und enthält diese Zensierung. Die Haupttabelle verwendet dagegen ausschließlich die 19 natürlichen Episoden. Deren Mittelwert ist eine bedingte Teilstichprobe, kein vollständiger unverzerrter 20-Episoden-Mittelwert. Gegen den historischen gemischten Wert liegt v4.2 deskriptiv um 42,22% bzw. 37,59 HNS-Prozentpunkte höher; gegen die natürliche Teilstichprobe um 46,00% bzw. 39,90 HNS-Prozentpunkte.',
'',
'Seaquest: Der Vorläufer ist der eigenständige JAX-Launcher vom 7. September, keine nachträglich zugewiesene nummerierte Scaffold-Version. Er verwendete GPT-6 Astra/high, v4.2 GPT-5.6 Sol/xhigh. Für dazwischenliegende nummerierte Seaquest-Scaffolds wurden keine separaten abgeschlossenen Finalruns gefunden. Beide hier verglichenen Finalpanels enthalten 20 natürliche Episoden; der große Rückgang betrifft auch Median und IQM und entsteht daher nicht nur durch einen einzelnen Spitzenscore.',
'',
'Alle älteren Haupttabellen-Läufe nutzten Sticky-Wahrscheinlichkeit 0,25, v4.2 nutzt 0. Beide v4.2-Läufe verwenden Sol/xhigh, die früheren Frostbite-Läufe Sol/high. Finalseeds sind verschieden; auch Prompt/Manual, Schutzfalten, Laufzeit-/Assetstände und tatsächlich genutzte Lernbudgets sind nicht durchgängig gleich. Ein einzelner Lernlauf pro Bedingung erlaubt keine kausale Rangfolge der Scaffold-Versionen oder Modelle. Die 20 Seeds sind Episodenreplikate, keine unabhängigen Lernreplikate. OCAtari/ALE-Ergebnisse aus anderen Foundry-Implementierungen gehören nicht zu dieser JAX-Scaffold-Reihe.',
'',
'## Tatsächlich genutztes Lernen','',
'| Spiel / Lauf | Modell | Zeit | Charged native frames |','|---|---|---:|---:|',
'| Frostbite ursprünglich | Sol/high | 104m15s, einschließlich Unterbrechung | 890.428 |',
'| Frostbite v2 | Sol/high | 26m16s | 126.313 |',
'| Frostbite v3 | Sol/high | 35m07s, Nutzerstopp | 444.627 |',
'| Frostbite v4 | Sol/high | 57m34s | 593.785 |',
'| Frostbite v4.2 | Sol/xhigh | 71m14s | 702.911 |',
'| Seaquest ursprünglich | Astra/high | 48m08s | 999.655 |',
'| Seaquest v4.2 | Sol/xhigh | 30m29s | 974.126 |',
'',
'## Methode und Quellen','',
'140 gespeicherte Finalrecords aus sieben Panels erneut aggregiert: 139 natürliche Episoden, eine Guard-Zensierung. Bestehende Aggregate wurden, soweit vorhanden, gegen die Einzelrecords geprüft. Kein vollständiger Runtime-Audit wiederholt; die historischen Audits behalten ihren ursprünglichen Umfang. Quellen sind durch Git-Commit, Pfad und SHA-256 in metrics.json und sources.json identifiziert. Die Originalreports unter sources/ enthalten historische Zahlen und Statusformulierungen; die zeitlich spätere Finalisierung von Frostbite v4 ist maßgeblich.',
'',
'Für den IQM wird die zentrale Hälfte der sortierten empirischen Verteilung gewichtet gemittelt; bei n=19 werden Randbeobachtungen anteilig gewichtet. Fehlende Versionen werden weder interpoliert noch als Nullresultate eingesetzt.',
'',
'HNS = 100 × (Score − Random) / (Human − Random). Referenzen: Frostbite Random 65,2 (0% HNS), Human 4.334,7 (100% HNS); Seaquest Random 68,4 (0% HNS), Human 42.054,7 (100% HNS). Quelle: [DeepMind DQN Zoo](https://github.com/google-deepmind/dqn_zoo/blob/master/dqn_zoo/atari_data.py). Das ist eine deskriptive Original-Atari-Referenzskala; gleiche JAX-/ALE-Bedingungen sind nicht nachgewiesen. Prozentuale Scoreänderungen und HNS-Prozentpunkte sind unterschiedliche Größen.','']
# Derive special values too, avoiding manually rounded arithmetic drift.
text='\n'.join(lines).replace('83,84%',num(hns(3645,'Frostbite'))+'%').replace('131,28%',num(hns(5670,'Frostbite'))+'%').replace('42,22%',num((5406.5/3801.5-1)*100)+'%')
(OUT/'BERICHT.md').write_text(text)
