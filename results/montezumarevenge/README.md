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
