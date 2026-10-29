"""Render the reviewed literature map from its row-level evidence."""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
data = json.loads((ROOT / "scores.json").read_text())
extensions = data.get("extensions", [])
game_count = len(data["rows"])
assert game_count == len({row["game"] for row in data["rows"]})


def number(value):
    return f"{value:,.10f}".rstrip("0").rstrip(".")


def linked(label, source):
    return f"[{label}]({source})" if source else label


def result(entry, missing="Not verified"):
    if not entry or entry.get("score") is None:
        return missing
    return linked(f"{number(entry['score'])} — {entry['method']}", entry["source"])


lines = [
    "# ALE reinforcement-learning high-score map",
    "",
    "Compiled on **26 October 2026** by a **GPT-6-Luna research agent**, with parent review. "
    + ("Extended on **27 October 2026** with local references and web research for sixteen requested games. " if extensions else "")
    + f"The map covers {game_count} games: the original twenty from our retained gameplay inventory"
    + (" and sixteen additional research requests. " if extensions else ". ")
    + "Inclusion of an additional game does not imply that we have played it. Scores are the highest "
    "published policy results located **among the surveyed sources**, not a certified exhaustive "
    "or current world leaderboard. Methods use different training amounts and evaluation contracts.",
    "",
    "Human high scores below are **historical reported world records** from the inspected "
    "2023 LBC table, except Donkey Kong's separately labelled community score. They are distinct "
    "from the professional-tester human references used for human-normalized score (HNS). "
    "Original record settings are not supplied in the historical table, so record comparisons "
    "are descriptive. These are Atari 2600/ALE titles; arcade-machine records are not substituted.",
    "",
    f"## {game_count}-game map",
    "",
    "Each linked score names its method or record source. Full candidate values, source table "
    "locations and available protocol details are in [scores.json](scores.json). "
    "‘Outside suite’ means outside the standard 26-game Atari100K suite; it is not a zero score.",
    "",
    "| Game | ALE policy score · method | Standard Atari100K score · method | Human high score reported in source | HNS human reference | HNS random reference |",
    "|---|---:|---:|---:|---:|---:|",
]
for row in sorted(data["rows"], key=lambda row: row["game"].casefold()):
    selected = row["ale_rl_best_verified_found"]
    candidates = [c["score"] for c in row["ale_rl_candidates_surveyed"]
                  if c.get("eligible_for_policy_max") and c.get("score") is not None]
    assert not candidates or selected["score"] >= max(candidates), row["game"]
    human = row.get("human_high_score")
    community = row.get("current_record_note")
    if human:
        record = linked(number(human["score"]), human["source"]) + " (historical HWR)"
    elif community:
        record = linked(number(community["score"]), community["source"]) + " (community)"
    else:
        record = "Not verified"
    ref = row.get("human_hns_reference")
    hr = number(ref["score"]) if ref else "No Atari57 reference"
    rr = number(ref["random_reference"]) if ref else "No Atari57 reference"
    lines.append("| " + " | ".join([
        row["game"], result(selected),
        result(row["atari100k_best_verified_found"], "Outside suite"), record, hr, rr,
    ]) + " |")

lines += [
    "",
    "## Budgets, evaluation and interpretation",
    "",
    "**Atari100K counts training interactions:** 100,000 environment steps with repeat four "
    "correspond to 400,000 native game frames. This is separate from the number of frames "
    "allowed in an evaluation episode. The standard column excludes extra offline datasets "
    "and externally pretrained models. Cases with unverified warm-up accounting are also "
    "separate. It uses original EfficientZero, EfficientZero V2, STORM and PaMoRL "
    "tables, CURL's original table and the comparison baselines identified in the JSON; BBF values are reproduced "
    "in PaMoRL Appendix I, Table 9. EfficientZero V2's original Pong result is 20.8; the "
    "2026 comparison reports it as 21, so the original value is retained.",
    "",
    "The broad ALE column selects the highest eligible numeric policy result in the surveyed "
    "candidate tables. It includes learned-model planning (MuZero), and Go-Explore's evaluated "
    "robustified policies. Go-Explore restores simulator states during exploration/training; "
    "its evaluated neural policies do not restore states. Its exploration-archive scores are "
    "excluded. The game-specific domain-knowledge variant is labelled explicitly in the JSON.",
    "",
    "| Method/regime | Training amount recorded in surveyed source | Evaluation frame cap | Selection/statistic qualification |",
    "|---|---|---|---|",
    "| Agent57 | Large-scale training; exact per-game budget not established here | 108,000 native frames / 30 simulated minutes | Maximum over training of a six-seed averaged 50-episode window; no sticky actions; repeat 4; initial NOOPs up to 30 |",
    "| MuZero | 20B-frame large-data regime | 108,000 native frames | Original supplement Table S1; no sticky actions; 30 random initial NOOPs |",
    "| LBC-BM | 1B-frame scale | Not established in inspected score table | LBC v1 Tables 7–8; missing evaluation/selection details remain unknown |",
    "| MEME | 1B-frame scale in LBC's comparison | Not established for these entries | LBC v1 Table 8 reproduces these scores; the earlier 200M MEME series is a separate regime |",
    "| Go-Explore, domain knowledge | Restore-assisted exploration followed by policy robustification | 400,000 native frames | Selected robustified policies, stochastic evaluation; sticky probability 0.25; separate from archive/search maxima |",
    "| Standard Atari100K | 100K interactions / 400K native training frames | Method-specific; unknown where not verified | STORM: final checkpoints, five seeds, 20 evaluation episodes per checkpoint. Other methods' statistics remain source-specific |",
    "",
    "A higher number across these regimes does not establish a controlled method advantage. "
    "The broad score column mixes source-specific checkpoint and averaging conventions; it is "
    "not a table of single-episode maxima or a common evaluation-frame experiment. "
    "Pitfall's displayed score and accumulated reward also require care because the displayed "
    "score starts at 2,000; human records and ALE returns are retained as their sources report them.",
    "",
    "## Additional-data and unverified-budget 100K reports",
    "",
    "These are kept outside the standard Atari100K column because the methods use offline "
    "data, pretraining, demonstrations or hybrid training, or because warm-up data accounting "
    "was not verified. They are source-specific reports, not evidence of a 100K total-data "
    "budget or a harmonized evaluation protocol.",
    "",
    "| Game | Additional-data score · method |",
    "|---|---:|",
]
for row in data["rows"]:
    extra = row.get("atari100k_data_augmented_comparison")
    if extra and extra.get("score") is not None:
        lines.append(f"| {row['game']} | {result(extra)} |")

lines += [
    "",
    "## Human references, gaps and sources",
    "",
    "HNS uses `100 × (score − random) / (human reference − random)`. The human and random "
    "reference columns use the pinned [DeepMind DQN-Zoo reference set](" + data["sources"]["hns"] + "), "
    "with [retained provenance](../atari-paper-scores-20260928/references/SOURCES_REFERENCES.md). "
    "Human records never replace that denominator. Arithmetic normalization does not make "
    "different horizons, settings or simulator versions equivalent.",
    "",
    "Missing ALE policy scores and missing Atari57 HNS pairs are marked in the table rather "
    "than replaced with zero. This bounded survey does not establish that no other result exists. "
    "Donkey Kong's 302,500 is a documented Atari 2600 community score, not an official world record. "
    "The record archive additionally lists Pitfall 114,000 and Private Eye 252,400 (Game 5); "
    "these setting-specific records remain separate in the JSON.",
    "",
    "The survey includes Agent57, MuZero, Muesli, MEME, Beyond the Rainbow, LBC-BM, "
    "Go-Explore, EfficientZero, EfficientZero V2, BBF, STORM and PaMoRL, with a bounded "
    "2026 check through RLPD-GX's comparison. It is not an exhaustive review of all papers "
    "through the compilation date. Sources that reproduce another method's result are "
    "identified in the row-level evidence; original method sources are used where verified.",
    "",
    "- [LBC arXiv v1](" + data["sources"]["lbc"] + "), Tables 5–8: candidate scores and historical reported human records.",
    "- [Agent57 supplement](" + data["sources"]["agent57"] + "): full-game results and evaluation contract.",
    "- [MuZero](" + data["sources"]["muzero"] + "), supplement Table S1: original large-data scores.",
    "- [Go-Explore author-hosted Nature paper](" + data["sources"]["go_explore"] + "): robustified-policy and exploration results.",
    "- [EfficientZero V2](" + data["sources"]["efficientzero_v2"] + "), Table 1: original Atari100K results.",
    "- [EfficientZero](" + data["sources"]["efficientzero"] + "), main Table 1 and supplementary Table 5: separately reported Breakout values.",
    "- [STORM](" + data["sources"]["storm"] + "), Table 2: original Atari100K results and evaluation statistics.",
    "- [PaMoRL](" + data["sources"]["pamorl_2024"] + "), Table 2 and Appendix I/Table 9: own results and baseline comparison.",
    "- [RLPD-GX](" + data["sources"]["rlpdgx_2026"] + "), Table 1: online/offline/hybrid comparison, separated by data access here.",
    "- [Atari Compendium record archive](" + data["sources"]["human_records_2600"] + ") and [JVGS community scores](" + data["sources"]["jvgs"] + "): additional setting-specific human scores.",
    "",
    "Rebuild this report with `python3 build_report.py`. No games, training runs or evaluations "
    "were executed for this literature map.",
]
if extensions:
    lines += [
        "",
        "## Extension and local references — 27 October 2026",
        "",
        "The screenshot contributed Fishing Derby, Asteroids, Amidar, Haunted House, Flag Capture, "
        "Breakout, Freeway, Enduro, Tennis and Phoenix. Bank Heist and Gravitar were already present. "
        "The additional written request contributed Boxing, Gopher, Robotank, Stargunner "
        "(‘Star gunner’), Skiing and Yars' Revenge. The original twenty data records are retained.",
        "",
        "The extension compiles existing local literature references as well as web evidence. "
        "Local JAXAtari or modified-game results remain separate from eligible ALE policy scores. "
        "See the [local reference index](LOCAL_REFERENCES.md), "
        "[extension evidence](extension-20261027.json) and "
        "[research notes](EXTENSION_NOTES_20261027.md).",
        "",
        "Freeway needs special care: STORM's reported 34 uses a pretrained DQN trajectory; "
        "its no-demonstration result is 0. PaMoRL's 33.8 uses a prefilled UP-action buffer "
        "whose budget accounting was not established. Those results are kept outside the "
        "strict standard column. The selected standard result is the highest eligible "
        "remaining candidate, [CURL at 26.7](https://proceedings.mlr.press/v119/laskin20a/laskin20a.pdf), Table 2. See the "
        "[Freeway protocol review](FREEWAY_PROTOCOL_NOTE_20261027.md). "
        "For Skiing, higher/less-negative return is better. Historical score scales, "
        "displayed score and accumulated reward remain source-specific.",
        "",
        "Haunted House and Flag Capture have local ESBM JAXAtari paper references of "
        "113,709 and 16.6 respectively (20,000-frame cap, Table S9). Their ALE policy "
        "scores, historical human records and Atari57 HNS references remain unverified.",
    ]
(ROOT / "README.md").write_text("\n".join(lines) + "\n")

if extensions:
    def cell(value):
        return str(value).replace("|", "\\|").replace("\n", " ")

    local_rows = [row for row in data["rows"] if row.get("local_score_references")]
    count = sum(len(row["local_score_references"]) for row in local_rows)
    local_lines = [
        "# Local score references for the 27 October 2026 extension",
        "",
        f"{count} retained literature-reference entries across {len(local_rows)} added games. "
        "These are previously extracted paper results and baselines, not gameplay runs "
        "performed by this repository. Published scores can have different simulators, "
        "variants, horizons, metrics and observation contracts. JAXAtari results do not "
        "enter the ALE maximum merely because a game has the same name.",
        "",
        "The main [score map](README.md) contains the separately sourced human/random HNS "
        "pairs. Row-level provenance, paper-author labels and local source-record IDs are "
        "preserved in [scores.json](scores.json). Nature DQN values use the retained "
        "Double-DQN Table 3 reprint and its five-minute protocol.",
        "",
        "| Game | Method / paper | Score | Metric | Simulator / variant | Local evidence | Published source |",
        "|---|---|---:|---|---|---|---|",
    ]
    for row in sorted(local_rows, key=lambda row: row["game"].casefold()):
        for ref in row["local_score_references"]:
            path = ref["path"]
            target = os.path.relpath(ROOT.parents[1] / path, ROOT)
            ids = ref.get("local_source_record_ids", [])
            label = Path(path).name + (": " + ", ".join(ids) if ids else "")
            source = linked(ref.get("source_location") or "Source", ref.get("source_url"))
            local_lines.append("| " + " | ".join(map(cell, [
                row["game"], f"{ref['method']} / {ref['paper']}",
                number(ref["score"]), ref["metric"], ref["simulator_variant"],
                linked(label, target), source,
            ])) + " |")
    (ROOT / "LOCAL_REFERENCES.md").write_text("\n".join(local_lines) + "\n")
