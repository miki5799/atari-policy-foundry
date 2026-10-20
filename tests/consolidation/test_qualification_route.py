import json
from pathlib import Path
import tempfile
import unittest
from jaxatari_harness.preparation import require_profile_route

class QualificationRoute(unittest.TestCase):
    def test_qualification_does_not_admit_scientific_profiles(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            route = root/'.local/jaxatari/run-storage-routing.json'
            route.parent.mkdir(parents=True)
            route.write_text(json.dumps({'supported_sources':{'core-qualification':{'commit':'a'*40}}}))
            require_profile_route(root, 'a'*40, {'id':'qualification-autonomous-trajectory-kingkong-v1','technical_only':True})
            for profile in ({'id':'paper-autonomous-trajectory-kingkong-v1','technical_only':True},
                            {'id':'qualification-autonomous-trajectory-kingkong-v1'}):
                with self.assertRaises(ValueError): require_profile_route(root,'a'*40,profile)
            with self.assertRaises(ValueError):
                require_profile_route(root,'b'*40,{'id':'qualification-autonomous-trajectory-kingkong-v1','technical_only':True})
