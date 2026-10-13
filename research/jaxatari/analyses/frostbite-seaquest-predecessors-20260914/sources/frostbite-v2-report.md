# JAXAtari Frostbite-v2 — fresh Sol/high result

Status: completed. Frozen policy `27af529088342a48b13f610969f0387edba21ae33ba9d96f4480b96348f44f0c`.

Final panel: 20 reserved episodes; 20 natural terminations; 0 decision-guard censors. Completed-return mean 3173.0, median 3000.0, IQM 3023.0. Range 2450.0–5480.0.

Learning: 2026-09-07T16:29:32.209703+00:00 to 2026-09-07T16:55:48.380218+00:00; 126,313 charged / 126,313 executed native frames. Learner exit 0; 0 recorded meta-agent interventions.

Initially fresh manual-only capsule, empty initial memory, gpt-5.6-sol/high. CPU, native JAXAtari, semantic object sensor v1, frameskip 4, per-frame sticky probability 0.25. Opaque environment clone probes during learning only; final policy sees public objects and its own memory.

Frostbite scaffold-v2 with 1,800 learning seconds / 500,000 charged native frames. Fresh manual-only context, unchanged Frostbite sensor and generic v2 prompts, no inherited findings or newly discussed redesign. Final evaluation is separately bounded.

All 4258 pinned files and policy hashes matched at verification. Every episode file and summary statistic was independently checked. Selected dependency files were checked in place, not bundled as a complete runtime image.

One independent learning session, not a controlled ALE-equivalence or scaffold/model comparison. Native reward alone does not establish screen progression. Detailed failures/censors remain in completed/result.json and status.json. CLI-reported session tokens, including cached input, are in completed/usage.json; unfinished/interrupted turns may lack final counters.

Learning ended voluntarily with learner exit 0 after about 26m16s, before either budget bound; 47 development episodes and six clone-probe requests. One request failed with an unknown checkpoint; it is preserved in the training log. No external repair or intervention.

Complete CLI usage: 7,360,987 input tokens, including 7,203,968 cached; 39,420 output tokens, including 17,146 reasoning tokens. Subsets must not be added again.

Descriptive comparison: original JAX Frostbite mean 2,591 / median 2,800 / IQM 2,750; this run mean 3,173 / median 3,000 / IQM 3,023. Historical OCAtari mean 7,041 / median 7,390 / IQM 7,347. Each is a single discovery session with differing conditions; original JAX was interrupted, learning budgets differ, and OCAtari used a different engine/model/prior. This is not a causal scaffold-v2 gain.
