# Committed Montezuma source snapshot

Exact source commit: `433b57505f3d13ff8d7c58c95059b777b31d5c31` on the separate
JAXAtari `montezuma-fidelity` branch. Exact base:
`88095dfc8f4cd0009b6814967a85e3921a36d2ec`.

The [binary-capable patch](88095dfc-to-433b5750.patch) preserves the full committed
delta. All seven changed source/test files are separately retained under
`source/`, at their original paths, alongside the original
[MIT license](source/LICENSE). [SOURCE_MANIFEST.json](SOURCE_MANIFEST.json)
records exact Git blobs, SHA-256 and byte sizes.

This is the source identity cited by the 12 October Montezuma skull diagnostic.
That historical diagnostic retains its bounded original scope. Archiving the
source adds no fidelity finding, test result, policy result or promotion.

To recover the source delta, use a separate upstream checkout that contains the
exact base. Set `ARCHIVE` to this collection's absolute path:

```sh
git switch -c review/montezuma-433b5750 88095dfc8f4cd0009b6814967a85e3921a36d2ec
git apply --binary "$ARCHIVE/88095dfc-to-433b5750.patch"
```

These recovery commands were not executed during archiving. Applying the patch
recovers source changes; it does not recreate the original commit object or a
complete frozen evaluation environment. Complete upstream code remains external.
