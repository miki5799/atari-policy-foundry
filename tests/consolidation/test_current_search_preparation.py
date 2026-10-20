"""Seven shared starts, central paths and admission failure, using fixture registry."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import test_foundation_preparation as fixtures
from jaxatari_harness import preparation
from jaxatari_harness.recipes import ResolvedRecipe, canonical
from jaxatari_harness.controllers import search_generation

class CurrentSearchPreparation(unittest.TestCase):
    def test_seven_starts_and_no_allocation_on_admission_failure(self):
        helper = fixtures.FoundationPreparation()
        with tempfile.TemporaryDirectory() as directory:
            f = helper.fixture(directory)
            profile = json.loads((fixtures.ROOT/'configs/scaffolds/current-search-independent-kingkong-v1.json').read_text())
            recipe = ResolvedRecipe(canonical({'schema_version':1,'profile':profile,
                'model':'gpt-6.1-sol','reasoning_effort':'xhigh'}))
            auth = f.root/'fixture-auth.json'
            auth.write_text('{}')
            original = f.registry.read_bytes()
            with helper.mocks(f), patch.object(search_generation,'inspect_selection',side_effect=ValueError('refused')):
                with self.assertRaises(ValueError):
                    preparation.reserve(recipe,'search-fixture',executable=f.executable,python=f.python,auth_file=auth)
            self.assertEqual(f.registry.read_bytes(),original)
            with helper.mocks(f), patch.object(search_generation,'inspect_selection',return_value={'identity':'fixture'}):
                run = preparation.reserve(recipe,'search-fixture',executable=f.executable,python=f.python,auth_file=auth)
            record = json.loads((run/'reservation.json').read_text())
            self.assertEqual(json.loads(f.registry.read_text())['next_seed'],100000007)
            starts = record['panel_starts']['A']+record['panel_starts']['V']+record['f_starts']
            self.assertEqual([x['seed'] for x in starts],list(range(100000000,100000007)))
            self.assertEqual(record['evaluation_seeds'],[100000005,100000006])
            self.assertEqual(record['generation_roots'],[str(run/'generations'/f'slot-{i:02d}') for i in range(1,5)])
            self.assertFalse((run/'private').exists())
