# Freeway 100K protocol check (2026-10-27)

**Recommendation:** Exclude STORM's Freeway 34 and PaMoRL's Freeway 33.8 from a strict standard Atari100K total-data-from-scratch maximum. Keep them in an optional demonstration/seeded-buffer comparison. The papers report 100K benchmark training, but do not show that these extra replay-buffer trajectories were counted inside the 100K environment-interaction allotment.

## STORM

Primary source: [STORM, NeurIPS 2023](https://papers.nips.cc/paper_files/paper/2023/file/5647763d4245b23e6a1cb0a8947b38c9-Paper-Conference.pdf), Section 5.3 (PDF p. 9), Table 2 (PDF p. 7), Appendix D Table 11 (PDF p. 18).

The paper says it “integrate[s] a single trajectory from Freeway into our extensive results” (Sec. 5.3), and explicitly gives a comparison “without incorporating Freeway’s trajectory in Table 2” (Sec. 5.3). In Table 2, the reported STORM Freeway score is 34; the separate “Freeway w/o traj” row is 0. Appendix D Table 11 states the demonstrations were “gathered using pre-trained DQN agents” and gives the Freeway trajectory as return 27, 2,048 frames × 4 = 8,192 native frames.

This is external demonstration data, not scripted exploration by the trained STORM agent. The paper gives the benchmark as 100K sample steps / 400K frames (Sec. 4.1), but does not document deducting the 8,192-frame demonstration from that budget. Thus use 0 for STORM in the strict total-data comparison; retain 34 as demo-assisted (100K online plus external demonstration) if showing the optional regime.

## PaMoRL

Primary source: [PaMoRL, NeurIPS 2024](https://papers.nips.cc/paper_files/paper/2024/file/ed5854c456e136afa3faa5e41b1f3509-Paper-Conference.pdf), Atari100K Table 2 / Appendix I Table 9 and Appendix M, “Initializations in Freeway” (PDF p. 30).

Appendix M says the method used “an initialized buffer with fulfilled ‘UP’ actions.” The authors explain this avoids the exploration difficulty of Freeway and is how their agent obtains initial reward experiences. The report does not specify the number of prefilled samples, how those observations/rewards were obtained, or whether that prefill is charged against the 100K environment interactions. This is not evidence that the extra buffer was collected as scripted initial exploration within the published 100K allotment; neither is it sufficient to prove those samples were uncounted. The accounting is undocumented, so exclude PaMoRL's 33.8 from the strict maximum unless the authors' method/code establishes that all prefill experiences count within the 100K budget. Retain it as a seeded-buffer result with this accounting caveat.

## Classification

| Result | Value | Evidence | Strict 100K total-data classification |
|---|---:|---|---|
| STORM with Freeway demo | 34 | Pretrained-DQN demonstration; trajectory length 8,192 native frames; Table 2 | Exclude; optional demo-assisted comparison |
| STORM without demo | 0 | Explicit “w/o traj” Table 2 row | Include |
| PaMoRL | 33.8 | Appendix M says replay buffer initialized with fulfilled UP actions; sample count/accounting unspecified | Exclude pending budget accounting; optional seeded-buffer comparison |

With these exclusions, the selected strict result among surveyed candidates is **CURL 26.7**, above BBF 25.5. CURL's original [Table 2](https://proceedings.mlr.press/v119/laskin20a/laskin20a.pdf) reports this result under its 100K interaction-step / 400K-frame protocol. The seeded-buffer PaMoRL score does not establish a strict-budget maximum.
