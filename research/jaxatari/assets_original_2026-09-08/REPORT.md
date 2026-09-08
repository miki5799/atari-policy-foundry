# Shared original-like JAXAtari assets installed

8 September 2026. The user explicitly requested replacement of the shared
alternative package and confirmed the official installer's ROM-ownership and
non-distribution declaration. The unmodified upstream installer completed with
host network access after a sandbox DNS failure before downloading.

The shared `.local/jaxatari/data/sprites` now contains 3,881 files: 3,353 changed
and 36 added relative to the earlier frozen replacement installation. The
installer also downloaded 69 state files. Original-ownership marker present;
alternative-assets marker absent. No second installation or old-asset backup
was created. Historical Git records and learner freezes were not deleted.

File-only check: the Montezuma start-room collision NPY now matches the bundled
PNG, with 6,264 occupied pixels instead of 17,280. This is not a gameplay test
or evidence of full-game correctness. No policies, game code or Python packages
were changed; no policy checks, episodes, or new learning runs were executed.

All worktrees using the shared default installation will load the new assets
in newly created game instances/processes. Already running programs may retain
cached old assets and should be restarted for manual play. OCAtari/ALE is
unaffected. Existing results retain their old asset identity; this replacement
does not retroactively revalidate them. Montezuma's old failed-run evidence is
preserved; starting a new game normally resets it, without loading saved states.

`record.json` records counts and an SHA-256 digest of the sorted compact JSON
mapping `relative data path -> file SHA-256` for all sprite/state files. Future
learning runs must freeze this new asset identity.
