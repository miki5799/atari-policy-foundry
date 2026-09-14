# JAXAtari Frostbite — Sol/high interrupted-continuation result

Status: completed. Frozen policy `947083e6ffb360308017e6bfd490a5bf3cea2a037b66a8ce52bcd1dccaf3cb90`.

Final panel: 20 reserved episodes; 20 natural terminations; 0 decision-guard censors. Completed-return mean 2591.0, median 2800.0, IQM 2750.0. Range 1080.0–3470.0.

Learning: 2026-09-07T13:47:29.281739+00:00 to 2026-09-07T15:31:44.667132+00:00; 890,428 charged / 890,428 executed native frames. Learner exit 0; 1 recorded meta-agent interventions.

Initially fresh manual-only capsule, empty initial memory, gpt-5.6-sol/high. CPU, native JAXAtari, semantic object sensor v1, frameskip 4, per-frame sticky probability 0.25. Opaque environment clone probes during learning only; final policy sees public objects and its own memory.

**Interrupted continuation:** the original learner was stopped by a full host disk. A new context continued using only its own saved work and visible prior history, with original deadline and frame budget preserved. Old checkpoint handles expired. This is not an uninterrupted fresh-context result. The first segment has no final CLI token counter located.

All 4208 pinned files and policy hashes matched at verification. Every episode file and summary statistic was independently checked. Selected dependency files were checked in place, not bundled as a complete runtime image.

One learning trajectory with an own-history continuation, not a controlled ALE-equivalence or scaffold/model comparison. Native reward alone does not establish screen progression. Detailed failures/censors remain in completed/result.json and status.json. CLI-reported session tokens, including cached input, are in completed/usage.json; unfinished/interrupted turns may lack final counters.
