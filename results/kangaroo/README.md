# Kangaroo

**Preliminary · v4.1.2–20M · GPT-6.1-Sol / xhigh.** One fresh learner run,
with a two-hour / 20-million-native-frame learning allowance.

![Kangaroo final returns](../../docs/assets/results/kangaroo.png)

| Final mean | Final median | IQM | Learning frames used |
| ---: | ---: | ---: | ---: |
| 24,846,100 | 24,846,100 | 24,846,100 | 4,004,531 |

One independent learner run; evaluation episodes are not independent learner replications.

JAXAtari semantic observations; no ALE equivalence or published-method ranking.

One deterministic 20M-frame horizon return, not a natural game-over return. Original 20-seed panel was retrospectively reduced to the first completed seed in scheduled order; original failures/cancellations remain retained.

Run: `jaxatari-kangaroo-v412-20m-gpt61-sol-xhigh-20261005-01`. Source: `be90484e938eb777130187f98a511dff1381f9e3`;
evaluation environment: `c805a3db961c9d1a503af5791b320965d337b02c`.
CPU, repeat four, sticky probability zero, no random startup NOOPs.

[Episode returns and provenance](result.json) · [Frozen policy](policy/policy.py) ·
[Six-game overview](../README.md)
