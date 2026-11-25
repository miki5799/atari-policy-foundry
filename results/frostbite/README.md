# Frostbite

**Preliminary · v4.1.2–20M · GPT-6.1-Sol / xhigh.** One fresh learner run,
with a two-hour / 20-million-native-frame learning allowance.

![Frostbite final returns](../../docs/assets/results/frostbite.png)

| Final mean | Final median | IQM | Learning frames used |
| ---: | ---: | ---: | ---: |
| 52,123 | 47,370 | 49,986 | 3,691,043 |

One independent learner run; evaluation episodes are not independent learner replications.

JAXAtari semantic observations; no ALE equivalence or published-method ranking.

Post-hoc environment correction to frostbranch-fix@654b5bb; original consumed 20-seed panel replayed, frozen policy unchanged. No untouched-panel claim.

Run: `jaxatari-frostbite-v412-20m-gpt61-sol-xhigh-20261005-01`. Source: `be90484e938eb777130187f98a511dff1381f9e3`;
evaluation environment: `654b5bb16902745038aeac42ee9acde2f723f3b6`.
CPU, repeat four, sticky probability zero, no random startup NOOPs.

[Episode returns and provenance](result.json) · [Frozen policy](policy/policy.py) ·
[Six-game overview](../README.md)
