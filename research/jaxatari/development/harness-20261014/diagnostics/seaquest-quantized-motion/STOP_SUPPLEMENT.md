# Activated stop-expiry supplement, before its worker measurement

The a6d3e91 attempt02 passed its declared checks. Reading every controller result
showed a weakness: the generic motion-then-stop case produces action15 in every
arm at every input. It therefore does not establish observable activation and
expiry in the same full-controller sequence. The pure helper expiry evidence
remains valid; the original record/contract is unchanged.

This separate zero-gameframe supplement leaves the policy bytes unchanged
(SHA6317c8bfa03640ab9b625dd91ab9cc77e8654ea8f2667438c00e5f2129fddbd3).
Two current/new actual Seatbelt workers receive retained candidate inputs0..85,
then three explicitly synthetic copies of input86 with episode_step86/87/88.
Objects, including player-y71 and Shark-y96, stay fixed in these copies. They
are not predicted native successors. Each policy reads the entire chronology
once after reset; no arbitrary internal state is injected.

The first suffix input must observably activate the extension: new/current
chosen modeled vertical endpoints differ, with new avoiding down and obtaining
gap>=10 under interval[-1,0], while current returns into gap9. At the second and
third zero, the extension has expired: new/current must have identical actions
and a downwards modeled target return is allowed. Requiring first activation
makes later equality meaningful. Report every action, y endpoint and declared
uncertainty gap; if this fails, retain failure and leave full-controller expiry
unqualified. Do not adjust policy parameters to manufacture the expected trace.

Reuses original worker/interpreter qualification and public provenance; only
this missing countercase is run. No repeated prior regression suite, game
runtime, simulation, providers, auth, reservation or native benefit claim.
