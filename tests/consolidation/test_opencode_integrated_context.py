"""Integrated Journal hooks against exact source; pure Node and mocked prepare only."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from jaxatari_harness.backends.opencode import runtime

ROOT = Path(__file__).resolve().parents[2]
ADAPTER = ROOT / 'src/jaxatari_harness/backends/opencode'
PIN = '73f2f88fbcb489520164a4e1b375e27313593260'
PREFIX = 'research/jaxatari/scaffolds/'
SOURCE_HASHES = {
    'plugin.mjs': '19ff1e6d0816f2795eb2643f3f7662ad0a2ebf7e9162e44efd8ca5c461805b12',
    'native_tools.mjs': '62654f2317be7f89e4cb5dedd137dbbce371f7907d5851ab414752b3fa9b8e58',
}
CONTRACT = {
    'operations': ['status', 'evaluate', 'evaluation_job', 'history', 'probe', 'research_extension'],
    'folds': ['exploration', 'model-validation', 'promotion'],
    'exploration_seeds': list(range(8)), 'required_research_artifacts': [],
    'stop_rule': 'none', 'research_methods': ['declare', 'result', 'context', 'submit'],
}

NODE_CHECK = r'''
import assert from 'node:assert/strict';
import {pathToFileURL} from 'node:url';
const current = (await import(pathToFileURL(process.argv[2]))).default;
const original = (await import(pathToFileURL(process.argv[3]))).default;
const contract = JSON.parse(process.argv[4]);

async function exercise(factory) {
  let mode = 'ok';
  const calls = [];
  const hook = await factory({contextProfile:'integrated', bridgeContract:contract,
    invokeSandboxShell:async (command, options) => {
      const encoded = command.match(/'([A-Za-z0-9+/=]+)'$/)?.[1];
      assert.ok(encoded, 'one inert base64 request, no shell execution');
      const request = JSON.parse(Buffer.from(encoded, 'base64').toString('utf8'));
      assert.equal(request.operation, 'research_extension');
      assert.equal(request.args.op, 'research');
      assert.equal(request.args.method, 'context');
      assert.deepEqual(options, {timeout_ms:120000, max_output_chars:60000});
      calls.push(request);
      if (mode === 'throw') throw Error('mock broker closed');
      const envelope = mode === 'envelope-error' ? {ok:false,error:'retained public error'} : {
        ok:true, result:{contract:'integrated', budget:{frames:calls.length},
          hypotheses:Array.from({length:30}, (_,i)=>({id:'h'+i,state:i===0?'open':'closed'})),
          receipts:Array.from({length:9}, (_,i)=>({id:'r'+i,measured:true})),
          candidates:Array.from({length:6}, (_,i)=>({sha256:'s'+i,evidence:[]})),
          accepted:{sha256:'accepted'}, unfiltered_source_field:'preserved'}};
      return {exitCode:mode==='exit'?1:0, truncated:mode==='truncated', timedOut:false,
        output:mode==='invalid-json'?'not json':JSON.stringify(envelope)};
    }});
  assert.deepEqual(Object.keys(hook.tool).sort(), ['research','research_evaluate',
    'research_evaluation_job','research_history','research_probe','research_status']);
  assert.equal(Object.hasOwn(hook.tool,'research_validate_submission'),false);
  assert.equal(Object.hasOwn(hook.tool,'research_write_stop'),false);
  const outputs = [];
  const system = async () => {
    const result = {system:['existing system']};
    await hook['experimental.chat.system.transform']({},result);
    outputs.push(result);
    return result;
  };
  await system();
  assert.equal(calls.length,1);
  await system(); // Same cached snapshot, no repeated context read.
  assert.equal(calls.length,1);
  const tool = {output:'unchanged public tool result'};
  await hook['tool.execute.after']({tool:'capsule_shell'},tool);
  assert.equal(tool.output,'unchanged public tool result');
  assert.equal(calls.length,2);
  await system();
  const compact = {context:['existing compaction']};
  await hook['experimental.session.compacting']({},compact);
  assert.equal(calls.length,3);
  outputs.push(compact);
  // Source integrated refreshes after every tool event, even without output.
  await hook['tool.execute.after']({tool:'another-tool'});
  assert.equal(calls.length,4);
  const unfiltered = await system();
  assert.match(unfiltered.system[1], /"unfiltered_source_field":"preserved"/);
  assert.match(unfiltered.system[1], /"id":"h29"/);
  assert.match(unfiltered.system[1], /"id":"r8"/);
  assert.match(unfiltered.system[1], /"sha256":"s5"/);
  assert.equal(unfiltered.system[1].includes('<public_research_snapshot>'),false);
  for (mode of ['exit','truncated','throw','invalid-json','envelope-error']) {
    const before = calls.length;
    await hook['tool.execute.after']({tool:'research'});
    await system();
    await system();
    assert.equal(calls.length,before+1); // Even unavailable snapshots are cached.
  }
  return {outputs,calls,description:hook.tool.research.description};
}
const source = await exercise(original);
const port = await exercise(current);
assert.deepEqual(port,source);
for (const bad of [undefined, {...contract,research_methods:['context']},
                   {...contract,operations:contract.operations.filter(o=>o!=='research_extension')}]) {
  await assert.rejects(()=>current({contextProfile:'integrated',bridgeContract:bad,
    invokeSandboxShell:async()=>{throw Error('must reject before invocation')}}));
}
console.log(JSON.stringify({source_pin:'73f2f88',differential_sequences:1,
  context_reads:port.calls.length, game_frames:0,model_calls:0,sdk_calls:0}));
'''


class OpenCodeIntegratedContext(unittest.TestCase):
    def test_dynamic_system_refresh_compaction_and_failure_match_pinned_source(self):
        node = shutil.which('node')
        self.assertIsNotNone(node, 'pure Node test requires an installed Node executable')
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            for filename, expected in SOURCE_HASHES.items():
                data = subprocess.check_output(['git', '-C', str(ROOT), 'show',
                    PIN + ':' + PREFIX + 'opencode_integration/' + filename])
                self.assertEqual(sha256(data).hexdigest(), expected)
                (directory / filename).write_bytes(data)
            # Neither implementation executes this bridge; the mock receives its
            # shell-quoted request and returns only synthetic public envelopes.
            (directory / 'public_bridge.py').write_text('# inert fixture\n')
            check = directory / 'differential.mjs'
            check.write_text(NODE_CHECK)
            result = subprocess.run([node, str(check), str(ADAPTER / 'native_plugin.mjs'),
                str(directory / 'plugin.mjs'), json.dumps(CONTRACT)], capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)['context_reads'], 9)

    def test_mock_prepare_passes_and_freezes_explicit_integrated_profile(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            capsule = root / 'capsule'
            capsule.mkdir()
            python, opencode = root / 'python3.12', root / 'opencode'
            python.write_bytes(b'mocked selected Python')
            opencode.write_bytes(b'mocked selected OpenCode')
            identity = {'executable':str(python), 'executable_sha256':runtime.sha(python),
                        'base_prefix':str(root), 'version':'3.12.0'}
            with patch.object(runtime, 'python_identity', return_value=identity), \
                 patch.object(runtime.subprocess, 'check_output', return_value=runtime.VERSION + '\n'), \
                 patch.object(runtime.sys, 'platform', 'darwin'):
                manifest = runtime.prepare(capsule, python, opencode, root / 'host',
                    context_profile='integrated', extra_plugin=ADAPTER / 'native_plugin.mjs',
                    extra_tools=['research_status','research_evaluate','research_evaluation_job',
                                 'research_history','research_probe','research'], native_contract=CONTRACT)
            self.assertEqual(manifest['context_profile'], 'integrated')
            generated = (root / 'host/research-plugin.mjs').read_text()
            self.assertIn('"context_profile": "integrated"', generated)
            self.assertIn('"research_methods": ["declare", "result", "context", "submit"]', generated)
            self.assertEqual(manifest['files'][str(ADAPTER / 'context_projection.mjs')],
                             runtime.sha(ADAPTER / 'context_projection.mjs'))
            self.assertEqual(manifest['files'][str(ADAPTER / 'native_plugin.mjs')],
                             runtime.sha(ADAPTER / 'native_plugin.mjs'))


if __name__ == '__main__':
    unittest.main()
