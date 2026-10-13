# Historical foundry figures — 7 September 2026

Five original German figures illustrate object observations, program behavior,
and historical learning evidence from the OCAtari/ALE foundries. The PNGs are
unchanged copies of the 3,200 × 1,800 originals assembled in
[NUDGE](https://github.com/miki5799/NUDGE). These are historical results, not the
current JAXAtari scores. No new gameplay or evaluation was performed for this
archive.

The game images were captured on 7 September 2026 in ALE on the known
development seed 0, with frameskip 4 and sticky-action probability 0.25. They
demonstrate behavior rather than estimate performance. The held-out panels
describe one frozen policy per game, not repeated independent discoveries.
Cumulative development bars are not isolated ablations; this archive supplies
no matched ablation comparison with current JAXAtari runs. Privileged discovery
tools and the clone-free execution of the reported policies remain distinct.

## Object observations and a stored world model

![Venture game image, public object observation, and stored hall map](../../../assets/legacy/01_objekte_und_weltmodell.png)

Venture's public objects omit the visible hall geometry. The right panel shows
the cells stored in the existing Warden program, not a ground-truth segmentation
of the image. The image pairs distinguish an actual start freeze from wall
contact. They use a prescribed demonstration driver, not `warden-v1`, and do
not reconstruct a historical death animation.

## A program explains a demonstrated sequence

![Frozen Kangaroo router-v1 actions, observations, internal counter, and rewards](../../../assets/legacy/03_policy_und_verhalten.png)

The Kangaroo demonstration uses the byte-identical frozen `router-v1` policy
(SHA-256 `19ce99093bd0cdd09164c7aab09cc5310264d56d364dfc3d9713b154e185d930`).
The trace shows two requested FIRE actions followed by ten NOOPs. Observations
precede `act`; the counter follows `act`; rewards follow the next environment
step. Sticky actions may alter execution, and object distances do not guarantee
collision distances. Higher-priority dodge guards can interrupt the excerpted
recovery logic.

## Other selected figures

| Figure | Reading limit |
| --- | --- |
| [02 — Kangaroo discovery](../../../assets/legacy/02_kangaroo_entdeckung.png) | Successful demonstration images accompany a historical journal event. The 7–12 pixel band is a policy constant, not an empirical success heatmap. Development IQM bars are cumulative, not additive causal effects. |
| [04 — Local repair, global damage](../../../assets/legacy/04_lokale_reparatur_globaler_schaden.png) | The Frostbite journal reports drowning counts of 20 → 5 and a return change of −2,567 points per seed. The counts are not 20 evaluation seeds. The escape-path explanation is schematic; the historical failure trace and paired individual returns are unavailable. |
| [06 — Performance, competence, robustness](../../../assets/legacy/06_leistung_kompetenz_robustheit.png) | Six historical 20-episode panels use separate game scales and retain guards. They are not a cross-game ranking. Montezuma is `robust_route` from 1 September: ten guarded episodes and several strong successful seeds leave the breadth of robustness unresolved. Private Eye and Bank Heist also identify specific older artifacts. |

## Provenance

[SOURCE_MANIFEST.json](SOURCE_MANIFEST.json) records the source-relative paths,
byte sizes, and SHA-256 hashes for all five PNGs and two original provenance
files. The source files were untracked in the NUDGE working tree; the recorded
commit identifies the surrounding checkout and does not imply that the files
were committed there.

The unchanged [German reading notes](source/LESEHINWEISE.md) and
[original source descriptions](source/sources.json) preserve the original
qualifiers and historical source pointers. Those two documents describe the
original six-figure set, including figure 05 (NUDGE Asterix P0/P3), which is
excluded from this selection. The mixed PowerPoint, raw capture data, and build
caches are not part of this archive. Source descriptions are provenance pointers,
not a packaged reproduction workflow or a new verification of their upstream
measurements.
