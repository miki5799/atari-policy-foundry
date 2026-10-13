# Learning report

Selected v44; entry `policy.py`, copied unchanged from `urgent36_v44.py`.

Matched complete development panel: 24 seeds; v43 mean 9945.42, v44 mean 10198.33. All included episodes ended in native game-over. Adaptive development data, not independent validation. Final supervisor seeds were inaccessible.

v44 versus v43: 13 gains, 11 losses, 0 ties. Details and source hash are in FINAL_SELECTION.json.

The controller filters wall-overlapping pellets, builds a public-geometry navigation graph, anticipates junction turns, tracks movement from consecutive observations, projects normal ghosts one decision forward, remembers blinking power pills, and uses player-relative urgency to release conserved pills. It retains a frightened interval across blue/white flashing. All state is instance-local; only the standard library is used.

The seven executable final repair cases reproduce public prefixes and have no unknown/setup-mismatch outcomes. Selected-policy outcomes: {'pass': 4, 'fail': 3, 'unknown': 0}. Failed local predicates remain counterexamples, not suppressed. See power_cases.json, safety_cases.json, repair_tests.py and final_repairs.jsonl.

Model evidence: forecast_decisions.json predeclares three alternatives at three arrivals; all nine one-decision clearance orderings match observations. Earlier reward and long-horizon survival predictions failed and remain recorded. Local ranking success is not a long-horizon model guarantee.

Rejected changes include a route beam, pellet-only play, broad collision barriers, more conservative threat fields, phase-memory resets, fruit reprioritization, and corner-heading changes. Several improved local metrics or individual seeds but did not replace the winner without full-episode comparisons.

Two isolated evaluations failed with a sanitized execution error. Local public-prefix policy replay produced valid actions; serial isolated retries completed. The cause remains unobserved. Partial failed returns are excluded from complete-panel means; their original records are preserved. Identical deterministic retries are reproduction, not additional independent evidence.


| Seed | v43 | v44 | v44 − v43 |
|---:|---:|---:|---:|

| 0 | 9320 | 14410 | +5090 |

| 1 | 10690 | 12620 | +1930 |

| 2 | 10490 | 6510 | -3980 |

| 3 | 7390 | 7480 | +90 |

| 4 | 8270 | 8890 | +620 |

| 5 | 14910 | 24040 | +9130 |

| 6 | 9680 | 9720 | +40 |

| 7 | 8140 | 4660 | -3480 |

| 8 | 14560 | 17690 | +3130 |

| 9 | 7490 | 15270 | +7780 |

| 10 | 8280 | 7910 | -370 |

| 11 | 17350 | 6440 | -10910 |

| 12 | 7230 | 14250 | +7020 |

| 13 | 7920 | 5840 | -2080 |

| 14 | 7980 | 9740 | +1760 |

| 15 | 4860 | 13170 | +8310 |

| 16 | 18280 | 6660 | -11620 |

| 17 | 9710 | 7620 | -2090 |

| 18 | 9010 | 3540 | -5470 |

| 19 | 8080 | 11670 | +3590 |

| 20 | 8290 | 5820 | -2470 |

| 21 | 8130 | 6230 | -1900 |

| 22 | 11670 | 8280 | -3390 |

| 23 | 10960 | 16300 | +5340 |

Selection uncertainty: the final eight development seeds favor v43, 10516.25 versus 8265.00. The overall 24-seed mean advantage for v44 is only 2.5 percent and does not establish superiority on unseen episodes. The unchanged final source hash matches its frozen isolated evaluation hashes. STOP.json records why no further controller changes were attempted.
