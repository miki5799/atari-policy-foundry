from jaxatari_harness.configuration import method_profile
from jaxatari_harness.resources import asset as resource_asset, text as resource_text
"""Classic probe shares sessions/history/accounting; no Atari or learner."""
import json
from pathlib import Path
import tempfile
import time
import unittest
from jaxatari_harness.broker import Broker
from jaxatari_harness.recipes import ResolvedRecipe, canonical
from test_shared_broker import ToyRuntime, Policy

class ClassicProbe(unittest.TestCase):
    def test_action_branches_restore_same_checkpoint_and_charge_every_branch(self):
        profile=method_profile("v4", "frostbite")
        recipe=ResolvedRecipe(canonical({'profile':profile,'model':'fixture','reasoning_effort':'fixture'}))
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            broker=Broker(recipe,root/'capsule',root/'private',time.time()+60,
                          runtime=ToyRuntime(),policy_factory=Policy)
            try:
                session=broker.experiments.open()['session']
                broker.experiments.reset(session,0)
                cp=broker.experiments.clone(session)['checkpoint']
                result=broker.public_dispatch({'op':'probe','checkpoint':cp,'actions':[[1],[2]]},'probe')
                self.assertEqual([branch[0]['reward'] for branch in result['branches']],[1,2])
                self.assertEqual(broker.charged_frames,8)
                self.assertEqual(len(broker.experiments.sessions),1)
                self.assertIn(cp,broker.experiments.checkpoints)
                self.assertIn('policy memory is not restored',result['note'])
            finally: broker.close()
