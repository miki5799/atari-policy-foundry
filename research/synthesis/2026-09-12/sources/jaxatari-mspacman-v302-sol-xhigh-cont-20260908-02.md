# Ms. Pac-Man v3.0.2 — completed cumulative continuation

GPT-5.6-Sol/xhigh, CPU, production source `dfdeb05`. Started 2026-09-08
07:59:59 UTC; learning finished 09:35:28 UTC; final evaluation finished
09:38:31 UTC. The run continued the exact frozen parent policy `50a8dd…591981`
in a fresh isolated context. The learner received a sanitized public-development
handoff but no parent final-panel data, private/native evidence or opaque parent
history handles. There was no coordinator game-specific intervention.

## Final result

Twenty pre-reserved held-out seeds 920000–920019, all natural game-over outcomes,
no guard/operational censors and no failed final episodes.

| Metric | Return | Original-Atari HNS | Descriptive change from parent final |
|---|---:|---:|---:|
| Mean | 3233.5 | 44.04% | +31.0% |
| Median | 2815 | 37.74% | +14.0% |
| IQM | 3026 | 40.92% | +24.1% |

Range 1440–5880; sample variance 1,316,529.2105. Parent and continuation used
different fresh held-out panels, so their comparison is descriptive rather than
paired. The final code/runtime remained unchanged across 4,204 pinned files;
final policy SHA-256 is `490fcfc3…126a0b`.

HNS uses random 307.3 / human 6951.6 from DeepMind dqn_zoo/atari_data.py. This
is an original Atari reference scale, not proof of JAXAtari/ALE equivalence.
The corresponding raw targets are 6951.6 for 100%, 10273.75 for 150% and
13595.9 for 200%; the continuation remains well below the requested
superhuman-performance objective.

## Learned change and evidence

The retained policy keeps the parent graph planner and adds only public respawn
handling. A visible reserve-life decrease begins the death interval; the policy
holds its last direction, clears player/ghost motion memory and resumes planning
after a greater-than-16-pixel visible displacement from the collision location.
It is behaviorally identical to the parent before the first life loss.

The inherited baseline was reproduced exactly at development mean 4013.75.
The selected policy reproduced mean 4237.5 (+5.6%) across the same eight natural
episodes. Across 32 matched post-death continuations using four replacement
sticky seeds, it recorded 7 return wins, 25 ties and 0 losses. Visible pellet-
layout replenishments increased from one to two across those development
episodes. These diagnostics support the narrow respawn mechanism but do not
establish robust multi-maze play.

Rejected complete-episode variants were: a broader interception trigger
(2598.75), blanket local flee rule (2885), close-pursuer reversal veto (3342.5),
and stronger frightened-ghost pursuit (3131.25). A reset only after visible
teleport scored 4191.25. This is evidence that naive extra caution or pursuit is
not enough; ordinary-ghost interception and long-horizon maze clearing remain
the main performance bottlenecks.

## Learning resources and storage

The learner ended normally after 5,729.12 wall-clock seconds with 1,470.88
seconds remaining. It charged and completed 376,699 native learning frames,
37.67% of the one-million-frame allowance. Final evaluation consumed 74,604
additional native frames outside the learning cap. The user-reported laptop
sleep/offline interval was recoverable but did not pause the fixed deadline;
its exact suspended duration was not independently measured.

The v3.0.2 lossless public-history fix worked: 94,278 rows and 163 branches used
139,331,900 compressed body bytes, or 139,373,628 accounted bytes (25.96% of
512 MiB). SQLite `quick_check` returned `ok`; no quota exhaustion occurred.
The stored database file is 440,569,856 bytes before whole-file gzip and
118,073,385 bytes afterward.

## Tokens, errors and retained limitations

The completed CLI turn reports 6,903,438 input tokens, including 6,775,808
cached and 127,630 uncached, plus 30,092 output tokens (15,366 reasoning output
reported separately). Total input plus output: 6,933,530. Intermediate token
counters were unavailable and every ~10K-frame record therefore says `unknown`;
the terminal record contains the exact completed-turn usage.

Recoverable errors are retained in the raw logs: 12 response-stream retries and
one model-list refresh timeout around connectivity/sleep; five tool-router
argument/process errors; three broker mailbox FileNotFound request failures;
missing `rg`; one accidental `olf` command; and three corrected `KeyError`
attempts in the maze-progress helper before it succeeded. Four startup state-DB
fallback warnings and one enforced sandbox-denial warning were also logged.
None altered the frozen policy/runtime or the 20 completed final episodes.

The input manifest also contains two coordinator-created policy-only bytecode
caches from a pre-launch compile check. They duplicate the declared inherited
policy sources and contain no hidden evidence, but remain a packaging limitation.
The user-reported sleep consumed wall time, the learner left 623,301 frames
unused, development selection still reused eight seeds, and this is one run
rather than repeated-run uncertainty.

## Artifacts

This directory retains the compact frozen policy, exact final result/freeze
metadata, usage, per-threshold progress log, learner memory/final message,
pre-run critique, sanitized handoff and launch records. Bulk histories, runtime
identity, capsule, transcript, evaluation logs and rejected variants remain in
the ignored raw artifact directory recorded in `summary.json`. No extra final
evaluation was run during archival.
