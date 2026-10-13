# Montezuma's Revenge: transfer diagnosis

**Separate diagnostic, outside the six-game results cohort.** An unchanged
OCAtari route policy is used to expose differences between ALE and JAXAtari.
The 8 October environment corrections improve pickup timing, selected geometry
and snake cleanup. They do not establish simulator equivalence.

| Recorded episode | Return | Native frames | Ending |
| --- | ---: | ---: | --- |
| Full ALE reference, reused | 38,400 | 22,642 | Natural |
| Corrected JAXAtari diagnostic | 4,900 | 4,951 | Natural, room 22 |

The first **146 requested actions** now match the ALE reference, while the first
native player mismatch still occurs at frame **130**. The policy reaches room 22;
remaining contact, timing and transition differences prevent a fidelity claim.
These are individual diagnostic trajectories, not a fresh held-out comparison.

[Compact diagnostic and source reference](diagnostic.json) · [Results overview](../README.md)

## Coordination update · 12 October 2026

The [retained status note](https://github.com/miki5799/atari-policy-foundry/blob/8a8d8d97e45f9d822f0041d62937f20b28f16b98/research/evaluations/montezuma-fidelity-status-20261012/STATUS.md)
separates ALE-fidelity differences, observation consistency and renderer/adapter
differences. The 38,400 / 4,900 returns remain the historical 8 October episodes;
the status review did not run a new evaluation. A separate skull diagnostic
completed during publication preparation and is retained in
[its original branch history](https://github.com/miki5799/atari-policy-foundry/blob/f142a9f9ef90f91ad606b8c2c4ce1dab59529554/research/evaluations/montezuma-fidelity-skulls-20261012/RESULT.md).
It keeps its bounded diagnostic scope and does not revise this dated table.

[Retained local simulator changes](../../archive/source-workspaces/jaxatari-fidelity/README.md)
provide the committed source patches and a separately labelled provisional
working-state capture. The external source checkout remains independent.

[Recorded-route videos and final-frame comparison](comparison-20261013/README.md)
retain the three existing ALE/old-JAX/new-JAX clips directly in Git. Each arm
replays its own recorded actions; their diagnostic scope remains separate from
this dated result table.
