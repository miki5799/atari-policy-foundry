#!/usr/bin/env python3
"""Bind a bounded literature comparison to retained, frozen run evidence.

This is a coordinator report. It neither launches games nor supplies learners
with historical findings. Missing paper fields remain unknown; no equivalence
or worldwide ranking is inferred from nominally matching game names.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import subprocess


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(repo, destination):
    inputs = []
    runtimes = {}

    def runtime_identity(commit):
        if commit not in runtimes:
            relative = "research/jaxatari/scaffolds/common/runtime.py"
            raw = subprocess.check_output(["git", "show", f"{commit}:{relative}"], cwd=repo)
            tree = ast.parse(raw)
            names = next(ast.literal_eval(node.value) for node in tree.body
                         if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "ACTION_NAMES" for t in node.targets))
            assert len(names) == 18 and names[0] == "NOOP"
            runtimes[commit] = dict(source_commit=commit, path=relative,
                                    sha256=hashlib.sha256(raw).hexdigest(), action_vocabulary=list(names),
                                    limitation="An18-name interface does not prove equivalent effective native actions or dynamics.")
        return runtimes[commit]

    def read(relative):
        path = repo / relative
        value = json.loads(path.read_text())
        inputs.append(dict(path=relative, sha256=digest(path)))
        return value

    cohort = read("results/selected-cohort.json")
    inventory = read("research/jaxatari/analyses/harness-research-milestone-20261014/inventory_analysis.json")
    literature = read("research/jaxatari/development/harness-20261014/literature-primary-additions.json")
    pilot = read("research/jaxatari/analyses/harness-research-milestone-20261014/journal_pilot_contract.json")
    retained = []
    for game, row in cohort["cohort"].items():
        config = row["configuration"]
        policy = repo / "results" / game / "policy/policy.py"
        assert digest(policy) == row["policy_sha256"], policy
        retained.append(dict(
            run_id=row["run_id"], game=game, family="v4.1.2-20M",
            source_commit=config["source_commit"], upstream_commit=config["upstream_commit"],
            policy_sha256=row["policy_sha256"], policy_path=str(policy.relative_to(repo)),
            learning_cap=config["native_frame_budget"], learning_used=row["learning_frames_charged"],
            learning_wall_cap_seconds=config["learning_seconds"],
            public_observation=config["observation_version"], development_access=config["diagnostic_access"],
            action_repeat=config["action_repeat"], sticky_probability=config["sticky_probability"],
            recorded_random_noop_start=config["random_noop_start"],
            native_seed_mapping=config["native_seed_mapping"],
            final_native_frame_horizon=config["evaluation_max_decisions"] * config["action_repeat"],
            final_operational_timeout_seconds=config["evaluation_episode_timeout_seconds"],
            final_episodes=row["recorded_episode_count"], final_outcomes=row["episode_outcomes"],
            natural_final_episodes=row["recorded_metrics"]["full_natural_episodes"],
            reported_return_mean=row["recorded_metrics"]["completed_returns_mean"],
            scientific_status="historical frozen policy; original final outcome and score semantics retained",
        ))
    for row in inventory["runs"]:
        if row["method"] != "A3.2":
            continue
        config = row["configuration"]
        policy = repo / "results/runs" / row["run_id"] / "policy/policy.py"
        assert digest(policy) == row["policy_sha256"], policy
        retained.append(dict(
            run_id=row["run_id"], game=row["game"], family="A3.2",
            source_commit=row["source_commit"], upstream_commit=row["upstream_commit"],
            policy_sha256=row["policy_sha256"], policy_path=str(policy.relative_to(repo)),
            learning_cap=row["learning_frame_cap"], learning_used=row["charged_learning_frames"],
            learning_wall_cap_seconds=row["learning_seconds_cap"],
            public_observation=config["observation_version"], development_access=config["diagnostic_access"],
            action_repeat=config["action_repeat"], sticky_probability=config["sticky_probability"],
            startup_noop_frames=config["startup_noop_frames"],
            final_native_frame_horizon=row["final_frame_horizon"],
            final_operational_timeout_seconds=config["evaluation_episode_timeout_seconds"],
            final_episodes=row["final_episodes"], natural_final_episodes=row["natural_final_episodes"],
            final_outcomes={"game_over": row["natural_final_episodes"]},
            reported_return_mean=row["valid_bounded_mean"],
            scientific_status="all six retained independent repetitions included, not best learner",
        ))
    assert len(retained) == len({row["run_id"] for row in retained}) == 12
    for row in retained:
        row["runtime_identity"] = runtime_identity(row["source_commit"])
    comparisons = []
    required = ["simulator", "simulator_version", "observation", "training_native_frames", "action_repeat",
                "sticky_probability", "start_regime", "evaluation_native_frame_horizon",
                "checkpoint_selection", "reward", "action_set", "evaluation_measure"]
    for own in retained:
        for paper in literature:
            scores = [score for score in paper["scores"] if score["game"] == own["game"]]
            if not scores:
                continue
            protocol = paper["protocol"]
            differences = []
            if protocol.get("simulator") is None:
                differences.append("paper simulator is unknown; simulator-family equivalence cannot be assessed")
            elif protocol["simulator"] != "JAXAtari":
                differences.append("different simulator; ALE/JAXAtari fidelity equivalence is not established")
            else:
                differences.append("same simulator family does not establish exact runtime/game-variant equivalence")
            if protocol.get("evaluation_native_frame_horizon") is not None and protocol["evaluation_native_frame_horizon"] != own["final_native_frame_horizon"]:
                differences.append("different declared episode horizon")
            if protocol.get("sticky_probability") is not None and protocol["sticky_probability"] != own["sticky_probability"]:
                differences.append("different sticky-action dynamics")
            if protocol.get("training_native_frames") is not None:
                differences.append("paper training amount differs from measured own learning cost; model pretraining is not charged as game frames")
            differences.append("paper observation/access or selection/measurement is not the own frozen-policy public-object final contract")
            comparisons.append(dict(run_id=own["run_id"], game=own["game"], source=paper["name"],
                                    url=paper["url"], paper_scores=scores,
                                    paper_protocol=protocol, direct_ranking_supported=False,
                                    differences=differences,
                                    missing_paper_protocol_fields=[field for field in required if protocol.get(field) is None]))
    result = dict(schema="foundry-own-literature-protocol-comparison-v1", checked_at="2026-10-15",
                  scope="Six preselected20M snapshots plus all six A3.2 repetitions; not every historical run or worldwide leaderboard.",
                  cohort_selection=cohort["selection"], input_sources=inputs, retained_runs=retained,
                  comparisons=comparisons,
                  future_pilot=dict(study_id=pilot["study_id"], status=pilot["status"], executed=False,
                                    shared_protocol=pilot["shared"], identities=pilot["identities"],
                                    unresolved_gates=pilot["prelaunch_gates"],
                                    efficientzero_training_amount_ratio=pilot["shared"]["native_frame_budget"] / 400000,
                                    limitation="100K own native learning frames versus EfficientZero400K; ratio is data allowance only, not an efficiency or quality ratio."),
                  conclusions=["No direct literature ranking is supported for these retained contracts.",
                               "Go-Explore exploration archive scores never substitute for absent robustified-policy evaluations.",
                               "All retained learners stay separate; no highest repetition is selected.",
                               "Own language-model pretraining and semantic objects differ from from-scratch pixel-RL access.",
                               "Future frozen studies require an updated own-protocol comparison; draft identities are not measured results."])
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "own-protocol-comparison.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    lines = ["# Eigene Runverträge und externe Referenzen", "", "Stand: 15. Oktober 2026. " + result["scope"], "",
             "Die Gegenüberstellung bindet zwölf erhaltene Learner an Source-, Policy- und Protokollidentitäten. "
             "Alle zwölf Policydateien wurden erneut gegen ihre erhaltenen Hashes geprüft. "
             "[Maschinenlesbare Bedingungen und fehlende Paperfelder](own-protocol-comparison.json) erhalten jede Quelle separat.", "",
             "| Eigenes Spiel / Run | Lernframes tatsächlich / Cap | Finalhorizont / Episoden | Episodenende | Erhaltener Returnmittelwert |", "|---|---:|---:|---|---:|"]
    for row in retained:
        endings = ", ".join(f"{key}:{value}" for key, value in row["final_outcomes"].items())
        lines.append(f"| {row['game']} · `{row['run_id']}` | {row['learning_used']:,} / {row['learning_cap']:,} | {row['final_native_frame_horizon']:,} / {row['final_episodes']} | {endings} | {row['reported_return_mean']:,g} |")
    lines += ["", "Die20M-Bezeichnung ist eine Lernobergrenze, keine tatsächlich genutzte Framezahl. "
              "Das Lernzeitlimit beträgt jeweils7.200 Sekunden. Die Finalhorizonte betragen20M bei der alten sechs-Spiele-Kohorte und800K bei den A3.2-Replikationen; "
              "natürliche Episoden können erheblich früher enden. Ein Horizon ist kein verbrauchtes Budget. "
              "Kangaroos24.846.100 sind ausdrücklich ein einzelner20M-Horizonprefix mit `decision_guard`, kein natürlicher Episodenreturn und keine20-Episoden-Finalserie. "
              "Historische Nullfelder zu NOOP-Starts werden als unbekannte Metadaten erhalten.", "",
              "| Referenzbedingung | Beziehung zu den erhaltenen eigenen Runs |", "|---|---|"]
    for paper in literature:
        lines.append(f"| [{paper['name']}]({paper['url']}) | {paper['comparison_limit']} |")
    lines += ["", "Damit ist für diese Vergleichsbasis keine direkte Rangfolge belegt. "
              "Selbst ein nominal höherer Rohreturn bedeutet bei anderer Mechanik, Sensorik, Eingriffsberechtigung, Stochastik oder Messung keinen Methoden- oder Rekordvorteil. "
              "Die eigenen semantischen Objekte und vortrainierten Sprachmodelle sind andere Ressourcen als Pixel-RL ohne diese Vorbedingungen. "
              "Auch ESBMs JAXAtari-Familienname belegt keine identische Spielrevision oder Wrapperbedingung. "
              "Donkey Kong und King Kong haben in den hier geprüften ALE-Papertabellen keinen identischen Referenzfall; ESBMs King-Kong-First-Level-Eintrag bleibt ausdrücklich eine andere Variante.", "",
              "Der nächste Journalpilot ist ein Entwurf:100K native Lernframes pro Learner und vier getrennte200K-Finals. "
              "Er ist unausgeführt und besitzt noch offene Laufzeit-/Kontext-/Panelidentitäten. "
              "Die100K-Lernmenge entspricht einem Viertel der400K nativen Trainingsframes von EfficientZeros veröffentlichtem Atari100K-Protokoll. "
              "Das ist ein Budgetverhältnis, kein gemessener Effizienzvorteil. "
              "Für neue Studien wird diese Gegenüberstellung anhand ihres eingefrorenen Vertrags aktualisiert.", ""]
    (destination / "OWN_PROTOCOL_COMPARISON.md").write_text("\n".join(lines))
    return dict(retained_learners=len(retained), policies_hash_verified=len(retained), nominal_comparisons=len(comparisons), direct_rankings=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.repo.resolve(), args.output.resolve())))
