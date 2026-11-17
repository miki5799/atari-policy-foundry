# Working memory

- Final `policy.py`; SHA-256 `522d47f40d542c5aea002376860673e6049d1f18adc69d34597c0be6176597ac`; standard library only; isolated seed-0 integrity return 2760.
- Valid cardinal actions move about four pixels; invalid turns queue; reverse is immediate. Seed-4 DOWN/UP predictions passed exactly at horizons 1 and 4.
- Infer direction and named colored-ghost velocity from consecutive public boxes. Lives is reserve icons (2,1,0), not total lives.
- Policy uses conservative Wall-box BFS, corridor-aligned eight-step ghost avoidance, and safe nearby blue-ghost pursuit.
- Evidence: construction mean 2390; unused exploration mean 1257.5; model-validation mean 1215; promotion mean 840. All episodes were natural game-over.
- Highest return 5090 came from global power staging with a verified 1600 fourth ghost, but it collapsed on unused arrivals and was rejected.
- No maze clear or 10,000-point extra life occurred; these remain the main multiplicative objectives.
