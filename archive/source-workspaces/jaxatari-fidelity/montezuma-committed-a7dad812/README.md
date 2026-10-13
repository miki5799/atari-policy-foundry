# Finalized Montezuma source snapshot

Exact source commit: `a7dad81254595c95a659fb2ed5fc48e411f97b8c` on the separate
JAXAtari `montezuma-fidelity` branch. Its direct parent and exact patch base is
`433b57505f3d13ff8d7c58c95059b777b31d5c31`.

The [full committed patch](433b5750-to-a7dad812.patch) retains the four changed
Python source files. Their original bytes and paths, plus the original
[MIT license](source/LICENSE), are separately retained under `source/`.
[SOURCE_MANIFEST.json](SOURCE_MANIFEST.json) records Git blob IDs, SHA-256, sizes
and the patch identity. Complete upstream code and runtime remain external.

Foundry commit `2a5e1f231c573db7d530b26e0d80439f3c7afae8` retains the existing
[chronological diagnostic report](https://github.com/miki5799/atari-policy-foundry/blob/2a5e1f231c573db7d530b26e0d80439f3c7afae8/research/evaluations/montezuma-chronological-20261013/RESULT.md)
and [final source freeze](https://github.com/miki5799/atari-policy-foundry/blob/2a5e1f231c573db7d530b26e0d80439f3c7afae8/research/evaluations/montezuma-chronological-20261013/final-freeze.json).
[RESULT_SOURCE_LINK.json](RESULT_SOURCE_LINK.json) pins both original records
and confirms byte identity between the four archived committed files and their
recorded source hashes. This is a source identity check only. The diagnostic's
bounded route-prefix scope and deferred room23 work remain unchanged; archiving
adds no execution, test, evaluation or broader fidelity claim.

All three working files from the earlier 13:05:51 UTC provisional capture differ
from this final commit; `rooms.py` was not part of that provisional selection.
The comparison is retained in `RESULT_SOURCE_LINK.json`. The earlier committed
and provisional collections remain immutable.

The [capture receipt](CAPTURE_RECEIPT.json) records a clean donor at the pinned
HEAD. HEAD, index hash, tracked diff hash and the four selected working-file
hashes matched before and after the read-only capture. Git reads used
`GIT_OPTIONAL_LOCKS=0`; no donor files, index or refs were changed.

To recover the final source from the remote base `88095dfc`, use a separate
upstream checkout containing that base and apply the two committed patches in
order. Set `ARCHIVE_ROOT` to the parent JAXAtari archive's absolute path:

```sh
git switch -c review/montezuma-a7dad812 88095dfc8f4cd0009b6814967a85e3921a36d2ec
git apply --binary "$ARCHIVE_ROOT/montezuma-committed-433b5750/88095dfc-to-433b5750.patch"
git apply --binary "$ARCHIVE_ROOT/montezuma-committed-a7dad812/433b5750-to-a7dad812.patch"
```

The provisional working patch is a separate historical state and is not part of
this final recovery sequence. These recovery commands were not executed during
archiving. Applying patches recovers source changes, not the original commit
objects, policy adapter or complete frozen evaluation environment.
