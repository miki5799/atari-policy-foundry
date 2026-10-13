# Ms. Pac-Man

**Preliminary · v4.1.2–20M · GPT-6.1-Sol / xhigh.** One fresh learner run,
with a two-hour / 20-million-native-frame learning allowance.

![Ms. Pac-Man final returns](../../assets/results/mspacman.png)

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
