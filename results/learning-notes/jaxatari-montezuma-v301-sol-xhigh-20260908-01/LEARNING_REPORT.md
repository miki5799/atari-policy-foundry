# Learning report

The supplied manual predicts a route from the initial chamber to lower floors,
the key, doors, treasure, and later difficulty levels. In this development
build, public experiments found a reproducible first-chamber softlock before
any reward source was reachable.

The limiting transition is the foot of the centre ladder. Joe descends normally
to `(77,65)`. Committing downward carries him left across the visible conveyor
until his approximate box is `(54,68)`, overlapping its left edge by about one
pixel. From there, all 18 actions, long random sequences, and varied sticky
continuations either leave him fixed or make him jump vertically. None moves
him toward the lower-left ladder, lower-right ladder, skull, key, or another
chamber. The upper doors separately block traversal without the inaccessible
key.

Approximately 520,000 native development frames were charged through final
validation. The principal
cross-checks are summarized in `MEMORY.md`; the complete experiment outputs are
also present in the retained learner transcript. No positive native reward,
inventory change, life loss, room transition, or native episode termination was
observed. Consequently the final controller cannot claim a positive-return
complete episode. It retains feedback-driven boundary probes and a generic
fallback in case final sticky dynamics expose a transition absent from the
development continuations.
