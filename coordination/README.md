# Local execution-state snapshots

These dated, read-only snapshots make local reservations and registry routing
inspectable from other environments:

- [Registry snapshot](local-registry-snapshot-20261013.json)
- [Working-ledger snapshot](local-ledger-snapshot-20261013.json), including
  pending diagnostic reservations present during consolidation

The designated runner's `.local/jaxatari/run-registry.json` and current working
ledger remain authoritative for execution. These snapshots do not allocate
seeds, certify panel freshness, or replace missing local state. Do not reconstruct
a registry as empty from a fresh clone. [Storage rules](../docs/RUN_STORAGE.md).
