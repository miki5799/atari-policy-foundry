# Retained local JAXAtari source changes

These collections preserve changes from the author's separate
[JAXAtari fork](https://github.com/miki5799/JAXAtari), whose upstream is
[k4ntz/JAXAtari](https://github.com/k4ntz/JAXAtari). No donor Git history is merged.
The original checkouts, index files and source files were not changed by the
archival operation. Complete upstream code, installations and runtime assets
remain external.

| Collection | Exact base | Retained state | Scope |
|---|---|---|---|
| [Committed Montezuma source](montezuma-committed-433b5750/README.md) | `88095dfc8f4cd0009b6814967a85e3921a36d2ec` | `433b57505f3d13ff8d7c58c95059b777b31d5c31` | Full committed patch; seven changed source/test files and original license |
| [Finalized Montezuma source](montezuma-committed-a7dad812/README.md) | `433b57505f3d13ff8d7c58c95059b777b31d5c31` | `a7dad81254595c95a659fb2ed5fc48e411f97b8c` | Full four-file committed source delta and original license; source hashes match the recorded 13 October diagnostic identity |
| [Provisional Montezuma working snapshot](montezuma-provisional-20261013T130551Z-3f9300c40d9d/README.md) | `433b57505f3d13ff8d7c58c95059b777b31d5c31` | Capture `3f9300c40d9d…` at 13:05:51 UTC, 13 October 2026 | Three uncommitted tracked source files, working patch and original license; no evaluated result |
| [Frostbite branch integration](frostbite-integration-655f8fdd/README.md) | `654b5bb16902745038aeac42ee9acde2f723f3b6` | `655f8fddfd7d8f8a52ef487fc41f49fcac3192f8` | Full integration patch and 13 selected target files including license; historical result remains at the base |

Each collection has a `SOURCE_MANIFEST.json` recording original paths, exact
bytes, SHA-256 and committed Git blob IDs. Uncommitted working files have
`git_blob: null`; their identities are hashes at the stated capture time.
Patches are generated artifacts with their own hashes, not original donor files.

The later clean Montezuma commit `a7dad812` is the source identity recorded by
Foundry diagnostic commit `2a5e1f231c573db7d530b26e0d80439f3c7afae8`. Its four
source files differ from the earlier provisional capture, which remains an
unchanged historical snapshot. The new collection records the existing result
and freeze pointers without repeating any execution or revising their scope.

[REMOTE_REFS_OBSERVATION.json](REMOTE_REFS_OBSERVATION.json) records a read-only
remote observation. At that observation, the fork's `montezuma-fidelity` branch
was still at `88095dfc` and `frostbranch-fix` at `654b5bb`. The local committed
changes therefore were not fully represented by those remote branches.

[MONTEZUMA_CAPTURE_RECEIPT.json](MONTEZUMA_CAPTURE_RECEIPT.json) and the Frostbite
[capture receipt](frostbite-integration-655f8fdd/CAPTURE_RECEIPT.json) record the
read-only donor observations. Git reads used `GIT_OPTIONAL_LOCKS=0`. The working
capture checks HEAD, index hash, staged and combined tracked diff hashes, and
rechecks the selected working-file hashes. A change during capture would require
a retry. These records describe the capture window, not subsequent donor edits.
The finalized Montezuma collection has its own
[capture receipt](montezuma-committed-a7dad812/CAPTURE_RECEIPT.json) for the later
clean donor state.

This preservation ran no game, policy, learner, source test or fidelity check.
It does not promote any source version or revise the dated Foundry results.
Original MIT notices are retained with each source selection; this does not
assign a repository-wide license to Foundry reports or other material.
