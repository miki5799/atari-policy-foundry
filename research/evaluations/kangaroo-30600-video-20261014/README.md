# Historical Kangaroo 30,600 video — 14 October 2026

User requested the early ~30k policy. Located frozen router-v1 in the older
OCAtari scaffold (not JAXAtari), source commit 0d95aafc3ed415c65057d0b72097d030ef4105ae.
Unchanged policy and source exported to outputs/kangaroo-30600-20261014/source.
Replay reuses consumed seed 1000 after checking main ledger and retained source
frozen panel/result. Manifest written before execution. No fresh panel, learning,
or policy adaptation. Current installed dependency versions recorded, not claimed
as an exact historical dependency freeze. Original source checkout untouched.

Natural termination: 30,600 reward, 5,690 decisions, 22,760 native frames.
Complete normal-speed 60fps video: 379.333 seconds, 640x840 nearest-neighbor RGB,
no audio. Full decode and final score preview verified. This policy rescues once
then farms the second layout (zero-based level 1); it does not clear that layout.

Video: outputs/kangaroo-30600-20261014/kangaroo-30600.mp4 (local untracked media).
To reproduce: export arcade and envs/kangaroo from the pinned commit into a
source directory beside render.py, then run with the retained source repository's
.venv/bin/python and system ffmpeg. The output manifest includes source hashes.
