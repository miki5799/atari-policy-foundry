# Working summary

Final `policy.py` SHA-256: `d15fe81356730afa72bfb715f2beff6672336ec6b85faf85f537a192de3499e7`.

Final incumbent is the radius-35/18 escape-aware wall-derived BFS plus observed-motion stall recovery in `policy.py`. Exploration seeds 0--7 returned 2010, 1150, 1380, 1680, 4190, 3410, 2270, 780 (mean 2108.75), all natural game overs. Its frozen precursor without stall recovery had mean 1842.5, then model-validation 3890/3170/3800/2150 (mean 3252.5) and promotion 520/620/970/520 (mean 657.5). The post-promotion stall fix improved six of eight reusable seeds but has no remaining protected fold. Radius 25 had mean 1416.25 but a 5010 peak and remains the peak/survival frontier. Radius 40, look-ahead filtering, always-on buffered turns, no pill memory, fruit detours, and corner bait were rejected.

Key mechanism: when already inside a ghost exclusion ring, allow routes that do not reduce distance; otherwise the ring disconnects every escape and invokes an unsafe fallback. Power pills must be remembered across blink-off observations, and BlueGhost/WhiteGhost pursuit can yield full 200/400/800/1600 chains.

Prospective M1 test history `ec0a0373ef7cd9f811283f2e0d495214:20` passed at horizons 1 and 8. Remaining major weakness is route instability/native buffered turn alignment; no maze was cleared and no 10,000-point extra life was reached.
