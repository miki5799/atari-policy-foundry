# Retained alternatives and headroom

| Capability | Evidence | Limitation |
|---|---|---|
| Highest matched full-episode mean | v52 (`policy.py`),6,960.42 over 24 seeds; VALIDATION.json | Adaptive selection; seed 13 loses 5,900 versus v22. |
| Previous incumbent | `candidate_v22.py`,6,638.33 on same 24 seeds; all five cases pass | Retained for regression comparison. |
| High narrow-cohort return | `candidate_v34.py`,first 4 mean 8,397.5,seed 3 return 18,910 | Broader 20 mean 6,252.5, below v22; not promoted. |
| Progression | Five observed refills, third maze reached; MAZE_PROGRESS.json | No fourth-maze arrival demonstrated. |
| Local survival | Two portal safety rankings; v3 tunnel loop | Quiet survival adds no return; censored results are not wins. |
| Executable repairs | Five versioned cases, all pass for v22/v52 | Prefix conditioning does not prove natural arrival. |
| Predictive accuracy | MODEL.md and ranking reports | Several predictions failed; no independent holdout. |

High-value headroom: ghost chains, reliable maze completion and later fruit.
Final policy uses fixed BlueGhost target value without predicting an entire chain
or frightened expiry. Directional danger and multi-food search did not maintain
episodic gains. Timer/white handling improved local capture but hurt full return.
Conditional reversal memory fixed local phase errors while losing elsewhere.
Safe-tunnel models and active waiting reduced return. Last density probe v57
gained on none of four matched seeds (three ties, one loss of 50).

Further work could model motion uncertainty, capture schedules, pause-aware control
memory and later mazes. Promotion would need matched full episodes and failure
inspection in addition to branches. The policy is not claimed optimal. STOP.json
records remaining resources and why this portfolio was not continued.
