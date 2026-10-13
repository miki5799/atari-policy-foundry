# Run summary

- Final artifact: `policy.py`, SHA-256
  `48db20cc40fd3379305d38f11f6612f2d408fd840bdf42a49312f47ffe00b3c6`,
  3776 bytes, standard library only. It estimates bomb velocity, primes a
  direction-matched arc, and farms normal/magic bomb rewards near screen center.
- Exploration seeds 0–7: returns 525, 675, 550, 475, 625, 775, 575, 475;
  mean 584.375. Formal model-validation mean 568.75; promotion mean 606.25.
- Formal predictions validated right ladder x=142 and center ladder x=75 under
  exact and replacement sticky streams. Details and histories are in `MODEL.md`.
- `climber_v6.py` preserves the progression frontier: it reaches y=21 but the
  tested final ascent always freezes and kills the Player without a bonus.
- Remaining high-value questions are rare rewarded-jump deaths, final-ladder
  phase synchronization, level looping, and possible score-based extra lives.
- One model-validation and one promotion fold were consumed. The final policy
  was frozen before both and was not changed after either result.
