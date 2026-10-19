"""Focused metadata-only check of the established reading-snapshot boundary."""
from pathlib import Path
import unittest

from prepare_results import supervisor_snapshot_runs


class SnapshotScopeTests(unittest.TestCase):
    def test_shared_catalog_does_not_expand_jaxatari_snapshot_to_other_families(self):
        rows = {
            "legacy-jaxatari": {},
            "jaxatari": {"kind": "research_run", "family": "4.1.2-20M"},
            "archive": {"kind": "archived_research_run", "family": "jaxatari-v3"},
            "ocatari": {"kind": "research_run", "family": "ocatari-v0"},
            "search": {"kind": "controlled_search", "family": "controlled-search-R"},
            "attempt": {"kind": "generation_attempt"},
        }
        paths = {rid: Path("fixture") / rid for rid in rows}
        selected = supervisor_snapshot_runs(paths, rows)
        self.assertEqual(set(selected), {"legacy-jaxatari", "jaxatari", "archive"})
        self.assertEqual(selected["jaxatari"], paths["jaxatari"])


if __name__ == "__main__":
    unittest.main()
