# Search portfolio and headroom

Final: `policy.py`, SHA-256
`522d47f40d542c5aea002376860673e6049d1f18adc69d34597c0be6176597ac`.

## Capability frontiers

| Frontier | Candidate | Evidence | Limitation / next test |
|---|---|---|---|
| Robust full-episode return | G/final `policy.py` | Seeds 0--3: 2760/1910/2450/2440; seeds 4--7: 1130/1080/2220/600 (`route-g*.json`). Exact seed-0 rerun: 2760. | Protected means fell to 1215 and 840. |
| Progression / deepest phase | G/final | Explored x=5..148/y=5..161 and ate up to 111 ordinary pellets. | No maze refill/clear; still maze 1. |
| Survival | Direct-away M, `route-m-unused.json` | Up to 778 decisions; mean 551 on seeds 4--7. | Mean return 1097.5, below G. |
| Repeatable reward rate | G/final | Repeated dots, pills and 200/400/800 chains; construction mean 2390. | Chains did not generalize consistently. |
| High-upside raw return | Global staging I, `route-i*.json` | Maximum 5090 and verified 1600 fourth ghost. | Eight-seed mean 1610; catastrophic 160/220 arrivals; source superseded. |
| Perturbation robustness | G/final | Eight reusable, four validation and four promotion arrivals; all natural game-over. | Return range 540--2760 outside construction. |
| Held-out predictive accuracy | M1 | Fixed seed-4 horizons 1/4 had zero error for reward/y and exact termination/lives. | One location and two continuations. |

## Headroom audit

- Current raw-return decomposition: mostly 10-point dots; occasional 50-point pills and 200/400/800 chains. Promotion was only 780/850/850/880.
- Largest reachable but underused reward source: a four-ghost pill chain (3000 total), especially the verified 1600 fourth ghost.
- Plausible qualitatively new reward/progression mechanism: learn the true corridor graph, clear maze one, and reach higher-value fruit/repeated mazes.
- Extra-life, timer, level-loop or repeatability effects: the 10,000-point extra life was never reached; repeatable four-ghost chains could unlock it and multiply duration.
- What prevents 2x/5x/10x: no power timer, identity loss, no multi-ghost graph forecast, conservative Wall boxes, no maze clear, and staging oscillation.
- Cheapest decisive experiment: branch naturally reached pill-adjacent checkpoints with predeclared consume/reverse/loop continuations and measure ordered ghost rewards plus death.
