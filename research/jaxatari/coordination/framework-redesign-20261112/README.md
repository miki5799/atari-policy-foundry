# Crosswalk for earlier runs

[CROSSWALK.jsonl](CROSSWALK.jsonl) joins the frozen source audit with the grouped
run inventory. It records 230 audited entries and 21 registry-only claims.
Among the audited entries, 25 include a proposed recipe, 13 refer to the S/R
example and 192 are archival. A mapping preserves provenance and proposes a
configuration; it establishes neither equivalent conditions nor a rerun mandate.

Run `python3 build_crosswalk.py` here to regenerate the file from the two tracked
inventories. For the successor contract, see the
[framework guide](../../../../docs/framework/README.md).
