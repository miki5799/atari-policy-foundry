/** Native public tools share exactly the shell transport's Seatbelt launcher. */
import {readFileSync} from 'node:fs';
import {createNativeIntegration} from './native_tools.mjs';
import {CONTEXT_INSTRUCTION, projectContext, INTEGRATED_RESEARCH_DESCRIPTION,
  integratedContextHooks} from './context_projection.mjs';

export default async function NativeResearchPlugin(input) {
  const profile = input.contextProfile ?? 'legacy';
  const bridgeSource = readFileSync(new URL('./public_bridge.py', import.meta.url), 'utf8');
  const integration = createNativeIntegration({invokeSandboxShell: input.invokeSandboxShell,
    bridgeSource, pythonExecutable: input.pythonExecutable,
    bridgeContract: input.bridgeContract, initialArtifactHashes: input.initialArtifactHashes});
  if (profile === 'legacy') return {tool: integration.tools, ...integration.hooks};
  if (profile === 'integrated') {
    // Exact 73f2f88 integrated Journal treatment; never project as full/compact.
    if (!integration.tools.research || !['declare', 'result', 'context', 'submit']
        .every(method => input.bridgeContract?.research_methods?.includes(method)))
      throw new Error('Integrated context requires its separate journal and accepted-submission contract');
    delete integration.tools.research_validate_submission;
    delete integration.tools.research_write_stop;
    integration.tools.research.description = INTEGRATED_RESEARCH_DESCRIPTION;
    return {tool: integration.tools, ...integratedContextHooks(integration.invokeBridge)};
  }
  if (!['full', 'compact'].includes(profile)
      || !input.bridgeContract?.research_methods.includes('context'))
    throw new Error('Stable full/compact context requires the separate broker journal contract');
  const snapshot = async () => {
    try {
      const answer = await integration.invokeBridge('research_extension', {op:'research', method:'context'});
      if (answer.exitCode !== 0 || answer.truncated) throw new Error('Context unavailable');
      return projectContext(JSON.parse(answer.output), profile);
    } catch {
      return {unavailable:true, note:'Retrieve research context explicitly. Do not invent missing evidence; the supervisor still owns the deadline.'};
    }
  };
  return {tool: integration.tools,
    'experimental.chat.system.transform': async (_input, output) => {
      output.system.push(CONTEXT_INSTRUCTION);
    },
    'tool.execute.after': async (_input, output) => {
      if (!output || typeof output.output !== 'string') return;
      output.output += '\n<public_research_snapshot>\n' + JSON.stringify(await snapshot()) + '\n</public_research_snapshot>';
    },
    'experimental.session.compacting': async (_input, output) => {
      output.context.push('Preserve selected candidate hashes, open hypothesis IDs, measured receipt IDs and submission status. Omitted records remain retrievable. ' + JSON.stringify(await snapshot()));
    },
  };
}
