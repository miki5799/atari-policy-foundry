# Final Kangaroo and Ms. Pac-Man v4.1.2 results

Both GPT-6-Sol/xhigh independent runs completed with learner exit code 0 and
unchanged frozen policies. The 20 reserved seeds per run were consumed.

| Game | Charged learning frames | Natural final episodes | Guard-censored final episodes | Mean recorded return | Median | IQM |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Kangaroo | 983,878 | 0 | 20 | 945,200 | 945,200 | 945,200 |
| Ms. Pac-Man | 949,450 | 20 | 0 | 3,967 | 3,205 | 3,426 |

**Kangaroo:** Every final episode stopped at the 200,000-decision guard, not
at natural game over. The repeated 945,200 return is the score at that guard;
there is no complete-episode mean or demonstrated natural survival endpoint.
The final policy apparently sustained scoring during long play, but the
truncation prevents interpreting that number as a full-game score.

**Ms. Pac-Man:** All 20 final episodes ended naturally. The raw-return mean
3,967, median 3,205 and IQM 3,426 describe this single fresh JAXAtari panel.

These games have distinct scoring scales and final seed panels. Both use
JAXAtari semantic-object observations with sticky probability 0 and repeat 4;
there is no ALE-equivalence claim. The raw per-seed evaluation records are
retained in `kangaroo-result.json` and `mspacman-result.json`, with full live
artifacts under the run roots listed in `launches.json`. Source and run
identities are pinned; Git/config provenance does not prove that an installed
dependency image remained unchanged.
