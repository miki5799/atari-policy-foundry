# Local Frostbite branch integration

Exact source commit: `655f8fddfd7d8f8a52ef487fc41f49fcac3192f8` on the separate
JAXAtari `frostbranch-fix` branch. Exact base:
`654b5bb16902745038aeac42ee9acde2f723f3b6`.

**This is a broad upstream-dev integration and JAXtari namespace migration.**
It is not a newly measured Frostbite correction. The existing corrected
Frostbite result identifies `654b5bb`; this archive does not replace it with
`655f8fdd` or claim a new result for the integrated tree.

The [full binary-capable patch](654b5bb-to-655f8fdd.patch) preserves all 436
change entries, including 190 renames, upstream game changes, documentation,
packaging, a poster rename and sprite data. The complete path/blob/size inventory
is [CHANGED_PATHS.json](CHANGED_PATHS.json). These broader upstream changes are
explicitly retained in the patch rather than described as author's Frostbite-only
work.

For reading, `source/` contains a narrow selection of the target Frostbite module
and mods, core/environment/wrapper/rendering interfaces, package metadata and the
original [MIT license](source/LICENSE): 13 files in total.
[SOURCE_MANIFEST.json](SOURCE_MANIFEST.json) records exact Git blobs, SHA-256,
original paths and byte sizes. Hundreds of unrelated target files and complete
upstream history are not separately copied.

The [capture receipt](CAPTURE_RECEIPT.json) records a clean donor at the pinned
HEAD, with identical index and tracked-state hashes before and after. No source
execution, tests, policy evaluation, fetch or donor mutation was performed.

To recover the integration delta, use a separate upstream checkout containing the
exact historical base. Set `ARCHIVE` to this collection's absolute path:

```sh
git switch -c review/frostbite-integration 654b5bb16902745038aeac42ee9acde2f723f3b6
git apply --binary "$ARCHIVE/654b5bb-to-655f8fdd.patch"
```

These recovery commands were not executed during archiving. Applying the patch
recovers source changes, not the original merge commit object or the historical
runtime. Complete upstream code remains external, and the reading selection is
not a runnable package.
