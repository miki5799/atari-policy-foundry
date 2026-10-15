#!/usr/bin/env python3
"""Reconcile bounded primary-source additions with retained paper-score evidence.

No worldwide leaderboard is computed. Returns retain their paper, setting,
metric, selection rule and provenance. A nominal game name is not a protocol.
"""
import argparse
import hashlib
import json
from pathlib import Path

TARGETS = {"kingkong", "donkeykong", "kangaroo", "seaquest", "frostbite", "mspacman", "pong", "asterix"}


def build(repo, destination):
    retained = repo / "research/atari-paper-scores-20260928/scores_with_hns.json"
    rows = json.loads(retained.read_text())
    selected = [r for r in rows if r["game"].replace("_", "").replace("-", "").lower() in TARGETS
                and r["metric"] == "raw_return"]
    additions = json.loads((destination / "literature-primary-additions.json").read_text())
    result = dict(schema="foundry-literature-inventory-v1", checked_at="2026-10-15",
                  scope="Eight candidate games; retained five-paper inventory plus bounded primary-source screening. Not an exhaustive world-record search.",
                  selected_games=sorted(TARGETS),
                  reused_source=dict(path=str(retained.relative_to(repo)), sha256=hashlib.sha256(retained.read_bytes()).hexdigest(),
                                     source_scope="Pinned 2026-09-28 numerical extraction; unchanged evidence reused, no repeated PDF reading."),
                  retained_raw_return_rows=selected, additions=additions,
                  comparison_rules=["Different simulator, reward, game variant, horizon or checkpoint selection prevents a direct ranking.",
                                    "Missing protocol fields are unknown, not assumed standard defaults.",
                                    "Evaluated policies and restoration-assisted search archives remain different evidence classes.",
                                    "ALE human normalization of a JAX score is nominal unless fidelity and protocol equivalence are independently established."])
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "literature-inventory.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    report = ["# Referenzinventar und Vergleichsgrenzen", "", "Stand: 15. Oktober 2026. " + result["scope"], "",
              f"Die vorhandene, versionierte Extraktion liefert {len(selected)} Rohreturn-Zeilen für die acht Kandidatenspiele. "
              "Alle Methoden, Varianten und Quellen bleiben getrennt im JSON; keine Auswahl des besten Papers ersetzt einen Protokollvergleich.", "",
              "| Primärquelle | Geprüfte Bedingungen | Beispielwerte | Bedeutung für eigene Runs |", "|---|---|---|---|"]
    for source in additions:
        values = "; ".join(f"{r['game']}: {r['value']:g}" for r in source.get("scores", [])) or "Keine neue Zahl übernommen"
        report.append(f"| [{source['name']}]({source['url']}) · {source['version']} | {source['protocol_summary']} | {values} | {source['comparison_limit']} |")
    report += ["", "Die eigene King-Kong-Auswahl hat in diesen ALE-Referenzen keinen gleichartigen Gegenpart. "
               "Der erhaltene ESBM-Eintrag ist ausdrücklich eine JAXAtari-First-Level-Variante mit 20K-Frame-Cap; "
               "ein anderer eigener Horizont oder eine andere Spielmechanik macht den Zahlenvergleich deskriptiv. "
               "Für Pong unterscheiden sich JAX- und ALE-Scoreskalen bereits nominal.", "",
               "Die Recherche nutzte Primärquellen, Suchbegriffe zu Atari-SOTA/2025/2026, BTR, MEME und direkte versionierte Paper-IDs. "
               "Agent57 wurde anhand der PMLR-Hauptarbeit und ihrer ergänzenden Tabellen geprüft; "
               "EfficientZero anhand der NeurIPS-Fassung mit32 Seeds. Atari100K bezeichnet dort100K Aktionen/400K native Frames "
               "und entspricht nicht unserem100K-Frame-Pilot. Muesli wurde anhand der veröffentlichten PMLR-Tabellen4/11 ergänzt; Go-Explore anhand der versionierten arXiv-Fassung2004.12919v6, Tabellen1b/3. Die sechs Go-Explore-Werte sind Restore-Suchresultate; ihre leeren Robustification-Zellen sind kein fehlender Policy-Score, den man aus der Suchspalte ersetzen darf. "
               "Die 2026er Relative-Value-Arbeit wurde gesichtet, ohne unvollständig geprüfte Zahlen zu übernehmen. "
               "Ein weltweiter Höchstwert oder eine universelle Rangliste ist damit nicht belegt. "
               "Die [eigene Protokollgegenüberstellung](OWN_PROTOCOL_COMPARISON.md) bindet die sechs veröffentlichten20M-Kohortensnapshots, alle sechs A3.2-Replikationen und den ausdrücklich unausgeführten100K-Pilot an ihre tatsächlichen Bedingungen. Neue Studien brauchen ihre eigene aktualisierte Gegenüberstellung.", ""]
    (destination / "LITERATURE.md").write_text("\n".join(report))
    return dict(retained_rows=len(selected), primary_sources=len(additions), added_scores=sum(len(s.get("scores", [])) for s in additions))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.repo.resolve(), args.output.resolve())))
