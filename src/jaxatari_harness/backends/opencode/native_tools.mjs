/** Trusted public-domain adapters. Never execute generated Python in this process. */
const string = {type: 'string'};
const integer = {type: 'integer'};
const strings = {type: 'array', items: string};
const nullableStrings = {anyOf: [strings, {type: 'null'}]};
const shellQuote = value => "'" + String(value).replaceAll("'", "'\\''") + "'";

export function createNativeIntegration({invokeSandboxShell, bridgeSource, initialArtifactHashes = {}, bridgeContract, pythonExecutable = "python3"}) {
  if (!bridgeContract || !Array.isArray(bridgeContract.operations)) throw new Error('Explicit native bridge contract required');
  const enableResearchExtension = bridgeContract.operations.includes('research_extension');
  let projection = null;
  const invokeBridge = async (operation, args = {}) => {
    const envelope = Buffer.from(JSON.stringify({operation, args: {...args, _initial_artifact_hashes: initialArtifactHashes}})).toString('base64');
    const command = shellQuote(pythonExecutable) + ' -I -S -B -c ' + shellQuote(bridgeSource.replace('BRIDGE_CONTRACT = None', 'BRIDGE_CONTRACT = ' + JSON.stringify(JSON.stringify(bridgeContract)) + '\nBRIDGE_CONTRACT = json.loads(BRIDGE_CONTRACT)')) + ' ' + shellQuote(envelope);
    const result = await invokeSandboxShell(command, {timeout_ms: operation === 'context' ? 10_000 : 120_000, max_output_chars: 60_000});
    if (result.timedOut) result.output += '\nNative request may already have executed. Inspect research_native_requests/ and its response_path or retained_response before resubmitting; pending does not mean uncharged.';
    return result;
  };
  const refreshContext = async () => {
    try {
    const answer = await invokeBridge('context');
    if (answer.exitCode !== 0 || answer.truncated) {
      projection = {scope: 'Context refresh failed; consult research_status and public artifact files.', error: answer.output.slice(-1000)};
      return;
    }
    try { projection = JSON.parse(answer.output); }
    catch { projection = {scope: 'Context refresh produced invalid JSON; consult public artifacts.'}; }
    } catch (error) {
      projection = {scope: 'Public context is stale/unavailable. This hook cannot extend the run deadline; the supervisor remains authoritative.', error: String(error).slice(0, 500)};
    }
  };
  const define = (operation, description, args) => ({
    description,
    args,
    async execute(values) {
      const answer = await invokeBridge(operation, values);
      // Native call metadata is audit information, never a private evaluator channel.
      return {title: operation, output: answer.output,
        metadata: {operation, exitCode: answer.exitCode, timedOut: answer.timedOut, truncated: answer.truncated}};
    },
  });
  const tools = {
    research_status: define('status', 'Read the authoritative public remaining wall-time/frame budget and development-fold state. Zero game frames.', {}),
    research_evaluate: define('evaluate', 'Submit an immutable source copy as a background development evaluation. Returns job ID and exact policy hash. Protected folds choose their own seeds and are one-way; use seeds=null. Use research_evaluation_job to obtain results. Does not submit the final held-out evaluation.', {
      policy: {...string, description: 'Capsule-relative Python source path, normally policy.py.'},
      fold: {type: 'string', enum: bridgeContract.folds},
      seeds: {anyOf: [{type: 'array', items: {type: 'integer', enum: bridgeContract.exploration_seeds}, minItems: 1, maxItems: 8, uniqueItems: true}, {type: 'null'}], description: 'Exploration seeds or null. Null for protected folds.'},
      max_decisions: {...integer, minimum: 1, description: 'Per-episode guard; typical initial value 3000. Censored outcomes remain explicit.'},
      workers: {...integer, minimum: 1, maximum: 2},
    }),
    research_evaluation_job: define('evaluation_job', 'Retrieve, cancel, or release your existing development evaluation using its opaque job ID. A timeout does not cancel or erase frame charges. Preserve completed results before release.', {
      job: string, action: {type: 'string', enum: ['result', 'cancel', 'release']},
    }),
    research_history: define('history', 'Read a selected page of an existing public history. Does not advance game frames. Full JSON is retained in the returned public artifact path; fields=null includes all public fields.', {
      history: string, start: {...integer, minimum: 0}, count: {...integer, minimum: 1, maximum: 128}, fields: nullableStrings,
    }),
    research_probe: define('probe', 'Execute predeclared action branches from your own opaque checkpoint. Uses the unchanged v4 public broker and charges every executed native frame. Full branch observations are saved as a public response artifact.', {
      checkpoint: string, actions: {type: 'array', minItems: 1, items: {type: 'array', minItems: 1, maxItems: 256, items: {type: 'integer', minimum: 0, maximum: 17}}},
    }),
    research_validate_submission: define('validate_submission', 'Zero-frame formal preflight for voluntarily finishing now. Checks syntax/size, required updated research files, development-fold gates, and original v4 STOP structure when required. Does not freeze the policy or end learning. Supervisor repeats authoritative validation after exit.', {policy: string}),
    research_write_stop: define('write_stop', 'Write and structurally validate the original v4 voluntary-stop certificate. Supply your own reasoning. This does not stop learning; final completion remains your explicit final answer plus valid artifacts.', {
      reason: {...string, minLength: 80}, unresolved_high_value_uncertainties: strings,
      candidate_experiments: {type: 'array', items: {type: 'object', additionalProperties: false,
        required: ['experiment', 'estimated_native_frames', 'expected_information', 'reason_not_run'],
        properties: {experiment: {...string, minLength: 1}, estimated_native_frames: {...integer, minimum: 0}, expected_information: {...string, minLength: 1}, reason_not_run: {...string, minLength: 1}}}},
    }),
  };
  if (enableResearchExtension) {
    tools.research = define('research_extension', 'Use the separately declared public research-contract protocol. This tool is only enabled in the redesigned-method arm. Request must be an object with op=research and its documented method.', {request: {type: 'object', additionalProperties: true}});
    tools.research.execute = async ({request}) => {
      const answer = await invokeBridge('research_extension', request);
      return {title: 'research', output: answer.output, metadata: {operation: 'research_extension', exitCode: answer.exitCode}};
    };
  }
  const operations = {status:'research_status',evaluate:'research_evaluate',evaluation_job:'research_evaluation_job',history:'research_history',probe:'research_probe',validate_submission:'research_validate_submission',write_stop:'research_write_stop',research_extension:'research'};
  for (const [operation, name] of Object.entries(operations)) if (!bridgeContract.operations.includes(operation)) delete tools[name];
  return {
    tools,
    invokeBridge,
    hooks: {
      'tool.execute.after': async (input) => {
        if (input.tool === 'capsule_shell' || Object.hasOwn(tools, input.tool)) await refreshContext();
      },
      'experimental.chat.system.transform': async (_input, output) => {
        if (projection === null) await refreshContext();
        output.system.push('Public research context projection (structural, not game advice). Budget/fold state is a snapshot; call research_status for current values. Notes are your own potentially incomplete hypotheses, not established facts. Full files and response artifacts remain available through capsule_shell.\n' + JSON.stringify(projection));
      },
      'experimental.session.compacting': async (_input, output) => {
        await refreshContext();
        output.context.push('Preserve these public research identifiers and remaining contract obligations. Do not infer outcomes from missing excerpts. Keep hypotheses distinct from measured evidence.\n' + JSON.stringify(projection));
      },
    },
  };
}
