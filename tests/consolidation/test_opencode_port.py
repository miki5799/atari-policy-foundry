"""New OpenCode port interfaces only; no model/provider/game execution."""
from contextlib import ExitStack
from copy import deepcopy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from jaxatari_harness.backends.opencode import OpenCodeBackend, JOURNAL_HOOKS
from jaxatari_harness.backends.opencode import public_bridge, runtime
from jaxatari_harness.backends.opencode.contracts import bridge_contract, required_rpc, validate_broker_contract
from jaxatari_harness.recipes import ResolvedRecipe, canonical


NATIVE = {'operations': ['status', 'evaluate', 'evaluation_job', 'history', 'probe',
                         'validate_submission', 'write_stop'],
          'folds': ['exploration', 'model-validation', 'promotion'],
          'exploration_seeds': list(range(8)),
          'required_research_artifacts': ['MODEL.md', 'FRONTIERS.md'],
          'stop_rule': 'v4-voluntary'}


def recipe(transport):
    options = {'transport': transport}
    if transport == 'native':
        options['bridge_contract'] = deepcopy(NATIVE)
    return ResolvedRecipe(canonical({'schema_version': 1, 'model': 'gpt-5.6-sol',
        'reasoning_effort': 'xhigh', 'profile': {'id': 'test-opencode', 'controller': 'autonomous',
        'backend': 'opencode', 'backend_options': options, 'policy_format': 'single-file',
        'learning_seconds': 7200}}))


class OpenCodePort(unittest.TestCase):
    def fixture(self, root):
        root = root.resolve()
        executable, python = root/'opencode', root/'python3.12'
        executable.write_bytes(b'pinned OpenCode')
        python.write_bytes(b'pinned Python')
        capsule, private = root/'capsule', root/'private'
        capsule.mkdir()
        private.mkdir()
        for name in ('RUN.md', 'TOOLS.md'):
            (capsule/name).write_text('{{LEARNING_START_UTC}} {{LEARNING_DEADLINE_UTC}}')
        for name in ('MODEL.md', 'FRONTIERS.md'):
            (capsule/name).write_text('template')
        source = root/'protected.py'
        source.write_text('private source')
        backend = OpenCodeBackend(executable, python, [source])
        identity = {'executable': str(python), 'executable_sha256': runtime.sha(python),
                    'base_prefix': str(root), 'version': '3.12.0'}
        return backend, capsule, private, executable, identity

    def prepared(self, root, transport, stack):
        backend, capsule, private, executable, identity = self.fixture(root)
        stack.enter_context(patch('jaxatari_harness.backends.opencode.backend.local_root', return_value=root/'shared-installation'))
        stack.enter_context(patch.object(runtime, 'python_identity', return_value=identity))
        stack.enter_context(patch.object(runtime.subprocess, 'check_output', return_value=runtime.VERSION+'\n'))
        stack.enter_context(patch.object(backend, '_prove_sandbox', return_value={'native_frames': 0}))
        stack.enter_context(patch.object(runtime, 'assert_catalog', return_value={'zero_model_calls': True}))
        selected = recipe(transport)
        backend.prepare(selected, capsule, private)
        manifest = backend._prepared[3]
        return backend, selected, capsule, private, executable, manifest

    def test_shell_native_whitelist_isolation_and_frozen_python(self):
        for transport in ('shell', 'native'):
            with self.subTest(transport=transport), tempfile.TemporaryDirectory() as temp, ExitStack() as stack:
                backend, selected, capsule, private, executable, manifest = self.prepared(Path(temp), transport, stack)
                self.assertEqual(manifest['expected_tools'][0], 'capsule_shell')
                self.assertEqual(len(manifest['expected_tools']), 1 if transport == 'shell' else 8)
                environment = manifest['environment']
                self.assertNotIn('OPENAI_API_KEY', environment)
                self.assertNotEqual(environment['HOME'], os.environ.get('HOME'))
                config = json.loads(Path(manifest['config']).read_text())
                self.assertEqual(config['mcp'], {})
                self.assertEqual(config['permission']['*'], 'deny')
                descriptor = json.loads(Path(manifest['descriptor']).read_text())
                self.assertEqual(descriptor['adapter'], str(Path(runtime.__file__).resolve()))
                plugin = (Path(manifest['host'])/'research-plugin.mjs').read_text()
                self.assertNotIn('source_commit', plugin)
                self.assertIn('"bridge_contract": null' if transport == 'shell' else '"model-validation"', plugin)
                runtime.verify_manifest(manifest)
                Path(manifest['identity']['executable']).write_bytes(b'changed interpreter')
                with self.assertRaisesRegex(RuntimeError, 'adapter freeze changed'):
                    runtime.verify_manifest(manifest)

    def test_native_fold_rpc_and_journal_requirements_are_not_translated(self):
        contract = bridge_contract(NATIVE)
        broker = SimpleNamespace(public_contract={'folds': contract['folds'], 'rpc': required_rpc(contract)})
        validate_broker_contract(contract, broker)
        broker.public_contract['folds'] = ['exploration', 'validation-a', 'validation-b']
        with self.assertRaisesRegex(ValueError, 'unsupported development folds'):
            validate_broker_contract(contract, broker)
        broker.public_contract['folds'] = contract['folds']
        broker.public_contract['rpc'].pop('probe')
        with self.assertRaisesRegex(ValueError, 'unsupported public RPC: probe'):
            validate_broker_contract(contract, broker)
        journal = deepcopy(NATIVE)
        journal['operations'].append('research_extension')
        journal['research_methods'] = ['declare', 'result', 'context', 'submit']
        journal = bridge_contract(journal)
        broker.public_contract['rpc'] = required_rpc(journal)
        with self.assertRaisesRegex(ValueError, 'separate broker journal'):
            validate_broker_contract(journal, broker)
        broker.public_contract['journal_hooks'] = list(JOURNAL_HOOKS)
        validate_broker_contract(journal, broker, context_profile='compact')

    def test_public_bridge_preserves_requests_and_exact_journal_source(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(public_bridge, 'CAPSULE', Path(temp).resolve()):
            source = 'class Policy:\n    def act(self, obs): return 0\n'
            (Path(temp)/'policy.py').write_text(source)
            contract = bridge_contract(NATIVE)
            with patch.object(public_bridge, 'BRIDGE_CONTRACT', contract), \
                 patch.object(public_bridge, 'exchange', return_value={'ok': True, 'result': {}}) as exchange:
                public_bridge.dispatch('evaluate', {'policy':'policy.py', 'fold':'model-validation'})
                self.assertEqual(exchange.call_args.args[0]['fold'], 'model-validation')
                self.assertEqual(exchange.call_args.args[0]['source'], source)
                with self.assertRaisesRegex(ValueError, 'unknown development fold'):
                    public_bridge.dispatch('evaluate', {'policy':'policy.py', 'fold':'validation-a'})
                with self.assertRaisesRegex(ValueError, 'outside declared'):
                    public_bridge.dispatch('research_extension', {'op':'research', 'method':'submit'})
            contract['operations'].append('research_extension')
            contract['research_methods'] = ['submit']
            with patch.object(public_bridge, 'BRIDGE_CONTRACT', contract), \
                 patch.object(public_bridge, 'exchange', return_value={'ok': True, 'result': {}}) as exchange:
                public_bridge.dispatch('research_extension', {'op':'research', 'method':'submit',
                    'policy':'policy.py', '_initial_artifact_hashes':{'private':'irrelevant'}})
                self.assertEqual(exchange.call_args.args[0], {'op':'research', 'method':'submit', 'source':source})
                with self.assertRaisesRegex(ValueError, 'paths must stay'):
                    public_bridge.dispatch('research_extension', {'op':'research', 'method':'submit', 'policy':'../private.py'})

    def test_backend_consumes_prepare_and_cleans_after_broker_error(self):
        with tempfile.TemporaryDirectory() as temp, ExitStack() as stack:
            backend, selected, capsule, private, executable, manifest = self.prepared(Path(temp), 'shell', stack)
            child = Mock(pid=12345, returncode=None)
            child.poll.return_value = None
            broker = SimpleNamespace(deadline=2_000_000_000, poll_once=Mock(side_effect=RuntimeError('broker failed')))
            launch = stack.enter_context(patch('jaxatari_harness.backends.opencode.backend.subprocess.Popen', return_value=child))
            cleanup = stack.enter_context(patch.object(runtime, 'cleanup_tools'))
            stop = stack.enter_context(patch('jaxatari_harness.backends.opencode.backend.stop_group'))
            with self.assertRaisesRegex(RuntimeError, 'broker failed'):
                backend.run(selected, capsule, private, broker)
            launch.assert_called_once()
            self.assertTrue(launch.call_args.kwargs['start_new_session'])
            self.assertEqual(launch.call_args.kwargs['env'], manifest['environment'])
            stop.assert_called_once_with(child)
            cleanup.assert_called_once_with(manifest)
            self.assertTrue(launch.call_args.kwargs['stdout'].closed)
            with self.assertRaisesRegex(RuntimeError, 'prepare is required'):
                backend.run(selected, capsule, private, broker)
        with tempfile.TemporaryDirectory() as temp, ExitStack() as stack:
            backend, selected, capsule, private, executable, manifest = self.prepared(Path(temp), 'native', stack)
            launch = stack.enter_context(patch('jaxatari_harness.backends.opencode.backend.subprocess.Popen'))
            with self.assertRaisesRegex(ValueError, 'broker.public_contract'):
                backend.run(selected, capsule, private, SimpleNamespace())
            launch.assert_not_called()

    def test_accepted_receipt_stops_owned_learner_without_timeout_label(self):
        with tempfile.TemporaryDirectory() as temp, ExitStack() as stack:
            backend, selected, capsule, private, executable, manifest = self.prepared(Path(temp), 'shell', stack)
            child = Mock(pid=12345, returncode=None)
            child.poll.return_value = None
            accepted = Mock()
            accepted.is_set.return_value = True
            broker = SimpleNamespace(deadline=2_000_000_000, poll_once=Mock(return_value=True),
                journal=SimpleNamespace(accepted_event=accepted), status=lambda:{})
            stack.enter_context(patch('jaxatari_harness.backends.opencode.backend.subprocess.Popen', return_value=child))
            cleanup = stack.enter_context(patch.object(runtime, 'cleanup_tools'))
            def stopped(process):process.returncode=-15
            stop = stack.enter_context(patch('jaxatari_harness.backends.opencode.backend.stop_group', side_effect=stopped))
            sleep = stack.enter_context(patch('jaxatari_harness.backends.opencode.backend.time.sleep'))
            outcome = backend.run(selected,capsule,private,broker)
            broker.poll_once.assert_called_once()
            sleep.assert_called_once_with(.5)
            stop.assert_called_once_with(child)
            cleanup.assert_called_once_with(manifest)
            self.assertFalse(outcome.deadline_reached)
            self.assertEqual(outcome.exit_code,-15)

    @unittest.skipUnless(shutil.which('node'), 'Node required for the native JS/Python interface')
    def test_native_js_executes_embedded_configured_bridge_without_provider(self):
        base = Path(runtime.__file__).parent
        with tempfile.TemporaryDirectory() as temp:
            # Exercise actual JS quoting -> Python inline-source -> public STOP
            # writer. No mailbox or game backend is involved in this operation.
            program = r'''
import {readFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {pathToFileURL} from 'node:url';
const [base, python, cwd, raw] = process.argv.slice(1);
const {createNativeIntegration} = await import(pathToFileURL(base+'/native_tools.mjs'));
const contract = JSON.parse(raw);
const integration = createNativeIntegration({bridgeContract:contract,pythonExecutable:python,
  bridgeSource:readFileSync(base+'/public_bridge.py','utf8'),
  invokeSandboxShell: async command => ({exitCode:0,timedOut:false,truncated:false,
    output:execFileSync('/bin/sh',['-c',command],{cwd,encoding:'utf8'})})});
if (Object.keys(integration.tools).join() !== 'research_write_stop') throw new Error('Tool contract escaped');
const result = await integration.tools.research_write_stop.execute({reason:'a'.repeat(80),
  unresolved_high_value_uncertainties:[],candidate_experiments:[]});
if (!JSON.parse(result.output).ok) throw new Error(result.output);
'''
            contract = {'operations':['write_stop'],'folds':[], 'exploration_seeds':[],
                        'required_research_artifacts':[], 'stop_rule':'v4-voluntary', 'research_methods':[]}
            subprocess.run([shutil.which('node'), '--input-type=module', '-e', program,
                str(base), sys.executable, temp, json.dumps(contract)], capture_output=True, text=True, check=True)
            self.assertEqual(json.loads((Path(temp)/'STOP.json').read_text())['decision'], 'stop')


if __name__ == '__main__': unittest.main()
