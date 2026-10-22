"""New game qualification and no-restart queue adoption, synthetic only."""
from pathlib import Path
import tempfile,json,unittest,importlib.util
from unittest.mock import patch
from test_seedbreadth_access import Backend,Finals
from test_terminal import FixtureRun
from jaxatari_harness import terminal
from test_experiment_profiles import NaturalRuntime,Policy
from jaxatari_harness.recipes import resolve
from jaxatari_harness.capsules import export
from jaxatari_harness.autonomous import AutonomousRun
from jaxatari_harness.execution import execute
ROOT=Path(__file__).resolve().parents[2]
NAMES=tuple(f'study-experiment-{arm}-mspacman-{condition}-v2' for condition in ('fixed0','broad8') for arm in ('free','rollout'))

class MsPacman(unittest.TestCase):
    def test_four_exports_and_full_lifecycles_use_correct_game_and_seed_access(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in NAMES:
                r=resolve(name,model='gpt-6.1-sol',reasoning_effort='xhigh');p=r.as_dict()['profile']
                capsule=Path(tmp)/(name+'-export');export(r,capsule)
                self.assertEqual(p['game'],'mspacman');self.assertEqual(p['final_panel_size'],20)
                self.assertEqual(p['supplemental_final_development_seeds'],[0])
                for f in ('GAME.md','AGENTS.md'):
                    self.assertEqual((capsule/f).read_bytes(),(ROOT/'configs/scaffolds/assets/a32-mspacman-source-v1'/f).read_bytes())
                self.assertNotIn('Seaquest',(capsule/'TOOLS.md').read_text())
                run=AutonomousRun(Path(tmp)/name,Backend(),Finals(),range(100000000,100000020),runtime=NaturalRuntime(),policy_factory=Policy,identity_provider=lambda:{'upstream_commit':p['upstream_commit']})
                result=execute(r,run)
                self.assertEqual(result['scoring']['primary_mean'],5.);self.assertEqual(len(result['episodes']),20);self.assertTrue(run.broker_closed)

    def test_monitor_only_adopts_closed_inherited_process_and_never_launches(self):
        spec=importlib.util.spec_from_file_location('amended_test_queue',ROOT/'research/jaxatari/studies/seedbreadth-access-v1/amended_queue.py');q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
        with tempfile.TemporaryDirectory() as tmp:
            run=Path(tmp)/'run';run.mkdir()
            record={'run_id':'existing','state':'running','pid':123,'started_at':'2026-10-21T00:00:00+00:00'}
            plan={'runs':{'existing':{'path':str(run)}}};state={'runs':[record]}
            # Use the production receipt publisher: a hand-written receipt previously
            # copied the consumer's wrong path and hid this integration failure.
            recipe=resolve('a2-kingkong-source-v1',model='fixture',reasoning_effort='fixture')
            reservation={'run_id':'existing','evaluation_seeds':[100000000]}
            fixture=FixtureRun(run,reservation)
            with patch.object(terminal.run_metadata,'update_terminal'),patch.object(terminal.run_metadata,'publish_terminal_report'),patch.object(terminal.archival,'compress_terminal',return_value=[]):
                terminal.execute_registered(recipe,fixture,reservation)
            with patch.object(q,'inherited_running',return_value=False),patch.object(q,'resources',return_value={}),patch.object(q.subprocess,'Popen') as spawn:
                self.assertTrue(q.monitor_inherited(plan,state,Path(tmp)));spawn.assert_not_called()
            self.assertEqual(record['state'],'completed');self.assertIsNone(record['returncode'])
            (run/'terminal-report.json').unlink();record['state']='running'
            # A private-path decoy must not be accepted as terminal closure evidence.
            (run/'private/terminal-report.json').write_text(json.dumps({'lifecycle':{'status':'completed','owned_close_succeeded':True},'reporting_status':'completed'}))
            with patch.object(q,'inherited_running',return_value=False):
                with self.assertRaises(RuntimeError):q.monitor_inherited(plan,state,Path(tmp))
