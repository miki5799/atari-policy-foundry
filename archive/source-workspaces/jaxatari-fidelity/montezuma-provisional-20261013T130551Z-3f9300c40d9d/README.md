# Provisional Montezuma working source

**Uncommitted source snapshot, not an evaluated result.** The capture began at
13:05:51 UTC on 13 October 2026 in the separate JAXAtari `montezuma-fidelity`
checkout, whose HEAD was `433b57505f3d13ff8d7c58c95059b777b31d5c31`.

Capture identity:
`3f9300c40d9dfcf2d5137b4352f891cd06e42a80e243a4f7487f633350d2f9be`.

The [working patch](433b5750-to-working.patch) and original working bytes retain
three tracked files at the stated time:

- `src/jaxtari/games/jax_montezumarevenge.py`
- `src/jaxtari/games/montezuma_revenge/core.py`
- `src/jaxtari/games/montezuma_revenge/renderer.py`

[SOURCE_MANIFEST.json](SOURCE_MANIFEST.json) records their SHA-256 and byte sizes.
Their `git_blob` values are null because these working bytes were not committed.
The unchanged [MIT license](source/LICENSE) is copied from the pinned HEAD with
its original blob ID. Untracked donor files are outside this capture.

HEAD, index hash, staged/combined tracked diff hashes and the selected file
hashes matched before and after the capture. Git reads used
`GIT_OPTIONAL_LOCKS=0`. The first capture attempt was stable; the manifest retains
the precise start/end times and donor observations. The donor can continue to
change after this snapshot without changing the archive's identity.

To recover these working bytes, start from the exact `433b5750` source tree in a
separate upstream checkout. If only the remote base `88095dfc` is available,
first apply the sibling committed patch, then this provisional patch:

```sh
git switch -c review/montezuma-provisional 88095dfc8f4cd0009b6814967a85e3921a36d2ec
git apply --binary "$ARCHIVE_ROOT/montezuma-committed-433b5750/88095dfc-to-433b5750.patch"
git apply --binary "$ARCHIVE_ROOT/montezuma-provisional-20261013T130551Z-3f9300c40d9d/433b5750-to-working.patch"
```

Set `ARCHIVE_ROOT` to the parent JAXAtari archive's absolute path. These recovery
commands were not executed during archiving. This collection has no validation
or evaluation receipt and must not replace a historical result's source identity.
Complete upstream code and runtime remain external.
