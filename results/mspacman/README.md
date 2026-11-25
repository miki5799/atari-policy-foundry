# Ms. Pac-Man

**Preliminary · v4.1.2–20M · GPT-6.1-Sol / xhigh.** One fresh learner run,
with a two-hour / 20-million-native-frame learning allowance.

![Ms. Pac-Man final returns](../../docs/assets/results/mspacman.png)

| Final mean | Final median | IQM | Learning frames used |
| ---: | ---: | ---: | ---: |
| 5,759.5 | 5,080 | 5,188 | 1,260,637 |

One independent learner run; evaluation episodes are not independent learner replications.

JAXAtari semantic observations; no ALE equivalence or published-method ranking.

Run: `jaxatari-mspacman-v412-20m-gpt61-sol-xhigh-20261007-01`. Source: `67180a1e0e6458e02dcf59c3c2efeefb858d91ca`;
evaluation environment: `c805a3db961c9d1a503af5791b320965d337b02c`.
CPU, repeat four, sticky probability zero, no random startup NOOPs.

[Episode returns and provenance](result.json) · [Frozen policy](policy/policy.py) ·
[Six-game overview](../README.md)

## Contract versions and sticky ablation

[`versions-and-sticky-ablation.json`](versions-and-sticky-ablation.json) holds the
final means of the Ms. Pac-Man contract versions (v3.0.1 to v5.x) and the paired
sticky-action ablation of both v4 policies, as compiled for the synthesis of
12 September 2026 (originally `research/synthesis/2026-09-12/metrics.json`, still
readable at published main `32f24def`). The thesis figures on Ms. Pac-Man versions
and the sticky ablation read it.

## v5.x runs

[`v5x-runs-20260911/`](v5x-runs-20260911/REPORT.md) holds the three v5.x discovery
runs of 8 September 2026 (v5.1, v5.1.2, v5.2): their frozen policies, learner
notes, results and the comparison report of 11 September 2026.
