King Kong policy run

Submission: policy.py, standard library only (no imports), 11565 bytes.
SHA256: 175b4070048e73f742f7959316ad2b755eb5dd67bba7ccbf6112a1e9f0aec50f

Completed all three permitted evaluation attempts:
- exploration: mean raw return 0.00; 11488 native frames.
- validation_a: mean raw return 450.00; 34293 native frames.
- validation_b: mean raw return 331.25; 32282 native frames.

Total development simulation: 78063 / 100000 native frames.

The final policy routes through ladders, traverses floor gaps to the right, tracks visible bomb motion, waits beside dangerous ladders, and times jumps around pursuing bombs. Changes after validation B use its public histories to address collisions during landings and bombs descending onto ladder exits. No additional native evaluation was available under the one-attempt-per-role contract.

Final local checks: source compiles, Policy() and reset() succeed, and every action is a Python int in 0..17 across 19529 recorded public observations. These replay checks do not estimate the changed policy return.

All evaluation calls were synchronous and completed. Final evaluation uses separate private starts and is performed by the coordinator after the held finish handshake.
