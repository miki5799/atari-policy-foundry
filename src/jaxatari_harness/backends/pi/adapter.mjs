/** Real pinned Pi SDK adapter. No default tools or resource discovery. */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {spawn} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {validateSelection,preflight as eventPreflight} from './events-v2.mjs';
import {EventBridgeV2} from './event-bridge.mjs';

const directory=path.dirname(fileURLToPath(import.meta.url));
const sha=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const sourceFiles=["backends/pi/adapter.mjs", "backends/pi/runner.mjs", "backends/pi/runtime-pin.json", "backends/pi/os-qualification.json", "backends/pi/inspect_model.mjs", "backends/pi/events-v2.mjs", "backends/pi/event-bridge.mjs", "backends/pi/event_contract.py", "backends/pi/backend.py", "backends/pi/runtime.py", "backends/pi/contracts.py", "backends/pi/process_tree.py", "backends/pi/__init__.py", "backends/pi/PROVENANCE.json", "backends/learner_runtime.py", "autonomous.py", "broker.py", "recipes.py"];
export function verifySourceClosure(config) {
  const expected=config.pi_source_closure;
  if(!expected||JSON.stringify(Object.keys(expected).sort())!==JSON.stringify([...sourceFiles].sort()))throw Error('Missing exact Pi source closure');
  for(const file of sourceFiles)if(sha(path.join(directory,'..','..',file))!==expected[file])throw Error('Pi source changed after preparation: '+file);
  return expected;
}
export function cleanupPreserving(original,cleanups){
  for(const cleanup of cleanups)try{cleanup()}catch(error){(original.cleanup_errors??=[]).push(error.constructor.name)}
  return original;
}
function installationTree(root) {
  const files=[];
  function visit(directory) {
    for(const entry of fs.readdirSync(directory,{withFileTypes:true})) {
      const file=path.join(directory,entry.name);
      if(entry.isDirectory())visit(file);else if(entry.isFile()||entry.isSymbolicLink())files.push(file);
    }
  }
  visit(root);files.sort((a,b)=>Buffer.compare(Buffer.from(path.relative(root,a)),Buffer.from(path.relative(root,b))));
  const digest=crypto.createHash('sha256');
  for(const file of files)digest.update(path.relative(root,file)+'\0'+(fs.lstatSync(file).isSymbolicLink()?'symlink:'+fs.readlinkSync(file):sha(file))+'\n');
  return {sha256:digest.digest('hex'),entries:files.length};
}
export function inspectRuntime(root=undefined) {
  const pin=JSON.parse(fs.readFileSync(path.join(directory,'runtime-pin.json'),'utf8'));
  if(process.version!==pin.node.version||sha(process.execPath)!==pin.node.sha256)throw Error('Unqualified Node runtime');
  root=root??pin.root;
  for(const [name,expected] of Object.entries(pin.files)) {
    if(sha(path.join(root,name))!==expected) throw Error('Unqualified Pi SDK source: '+name);
  }
  const tree=installationTree(root);
  if(tree.sha256!==pin.installation_tree.sha256||tree.entries!==pin.installation_tree.entries)throw Error('Unqualified Pi dependency tree');
  return {...pin,root,node_version:process.version,node_executable_sha256:sha(process.execPath)};
}

export function eventWriter(file,identity,budget=()=>null) {
  let sequence=fs.existsSync(file)?fs.readFileSync(file,'utf8').trim().split('\n').filter(Boolean).length:0;
  return (type,data={})=>{
    const event={schema:'foundry-event-v1',sequence:++sequence,time:Date.now()/1000,
      monotonic:performance.now()/1000,actor:'pi_sdk',observation:'direct_sdk_event',
      identity,correlation:{},budget:budget(),type,...data};
    fs.appendFileSync(file,JSON.stringify(event)+'\n');return event;
  };
}

export function sandboxExecutor(config,capsule,publicPython) {
  if(sha(config.codex_executable)!==publicPython.proof.cli_sha256) throw Error('Sandbox executable changed');
  const qualified=JSON.parse(fs.readFileSync(path.join(directory,'os-qualification.json'),'utf8'));
  if(publicPython.proof.cli_sha256!==qualified.sandbox_cli_sha256)throw Error('Pi tool sandbox has no matching qualification');
  return async(args,signal)=>{
    if(typeof args.cmd!=='string'||Buffer.byteLength(args.cmd)>200000) throw Error('Invalid bounded command');
    if(args.workdir && path.resolve(capsule,args.workdir)!==path.resolve(capsule)) throw Error('Only capsule workdir allowed');
    if(signal?.aborted) throw Error('Operation aborted before tool effect');
    const argv=['sandbox','-P','learning','-C',capsule,...publicPython.cli_options,'--','/bin/zsh','-c',args.cmd];
    const environment={...process.env,...publicPython.environment};
    for(const key of Object.keys(environment)) if(key.startsWith('CODEX_')||key.startsWith('NODE_REPL_')) delete environment[key];
    return await new Promise((resolve,reject)=>{
      const child=spawn(config.codex_executable,argv,{cwd:capsule,env:environment,detached:true,stdio:['ignore','pipe','pipe']});
      const chunks=[];let bytes=0;let cutoff=false;let aborted=false;
      const stop=()=>{try{process.kill(-child.pid,'SIGTERM')}catch{}
        const force=setTimeout(()=>{try{process.kill(-child.pid,'SIGKILL')}catch{}},1000);force.unref();};
      const abort=()=>{aborted=true;stop();};signal?.addEventListener('abort',abort,{once:true});
      const timer=setTimeout(()=>{cutoff=true;stop();},Math.min(args.timeout_ms??120000,120000));
      const collect=data=>{bytes+=data.length;if(bytes<=2000000)chunks.push(data);else{cutoff=true;stop();}};
      child.stdout.on('data',collect);child.stderr.on('data',collect);
      child.on('error',error=>{clearTimeout(timer);signal?.removeEventListener('abort',abort);reject(error)});
      child.on('close',(code,exitSignal)=>{clearTimeout(timer);signal?.removeEventListener('abort',abort);
        resolve({content:[{type:'text',text:Buffer.concat(chunks).toString('utf8')}],
          details:{exit_code:code,signal:exitSignal,aborted,output_or_timeout_limited:cutoff},isError:aborted||cutoff||code!==0});
      });
    });
  };
}

export async function createFoundrySession({config,capsule,privateDir,systemPrompt,execute,budget,
  modelRuntime:providedRuntime,model:providedModel,resumeFile=null}) {
  // Synthetic lifecycle fixtures explicitly inject their native FauxProvider runtime.
  // Every production session must retain the exported source identity.
  const closure=providedRuntime?null:verifySourceClosure(config);
  const eventContract=validateSelection(config);
  if(eventContract)eventPreflight(config,privateDir,{resume:!!resumeFile});
  const identity=inspectRuntime(config.pi_sdk_root);
  const sdk=await import(path.join(identity.root,'dist/index.js'));
  const ai=await import(path.join(identity.root,'node_modules/@earendil-works/pi-ai/dist/index.js'));
  const {createExtensionRuntime}=await import(path.join(identity.root,'dist/core/extensions/loader.js'));
  const agentDir=path.join(privateDir,'pi-home');
  if(!resumeFile)fs.mkdirSync(agentDir,{mode:0o700});
  else if(!fs.existsSync(agentDir))throw Error('Missing persisted Pi home');
  if(!providedRuntime && config.pi_auth_source && !resumeFile) {
    fs.copyFileSync(config.pi_auth_source,path.join(agentDir,'auth.json'),fs.constants.COPYFILE_EXCL);
    fs.chmodSync(path.join(agentDir,'auth.json'),0o600);
  }
  const settings=sdk.SettingsManager.inMemory({compaction:{enabled:false},retry:{enabled:false,provider:{maxRetries:0}},
    cacheWarming:'off',enableAnalytics:false,enableInstallTelemetry:false,packages:[],extensions:[],skills:[],prompts:[],defaultTools:[]});
  const extensions={extensions:[],errors:[],runtime:createExtensionRuntime()};
  const loader={getExtensions:()=>extensions,getSkills:()=>({skills:[],diagnostics:[]}),getPrompts:()=>({prompts:[],diagnostics:[]}),
    getThemes:()=>({themes:[],diagnostics:[]}),getAgentsFiles:()=>({agentsFiles:[]}),getSystemPrompt:()=>systemPrompt,
    getSystemPromptSource:()=>undefined,getAppendSystemPrompt:()=>[],getAppendSystemPromptSources:()=>[],
    extendResources:()=>{throw Error('Resource discovery is forbidden')},reload:async()=>{}};
  const runtime=providedRuntime??await sdk.ModelRuntime.create({authPath:path.join(agentDir,'auth.json'),modelsPath:config.pi_models_path??null,
    modelsStore:new ai.InMemoryModelsStore(),refreshOnCreate:false,allowModelNetwork:false});
  const model=providedModel??runtime.getModel(config.provider,config.model);
  if(!model||model.provider!==config.provider||model.id!==config.model)throw Error('Pinned provider/model unavailable; no fallback');
  if(sdk.isVirtualModel?.(model))throw Error('Virtual provider/model routing is not a qualified comparison condition');
  const manifest={schema:eventContract?'foundry-pi-adapter-event-v2.1':'foundry-pi-adapter-v1',sdk_version:identity.version,sdk_files:identity.files,
    source_closure:closure,pre_reservation_identity:config.pi_pre_reservation_identity??null,
    sdk_installation_tree_sha256:identity.installation_tree.sha256,
    node_version:identity.node_version,node_executable_sha256:identity.node_executable_sha256,
    model:model.id,provider:model.provider,api:model.api,thinking_level:config.reasoning_effort,
    system_prompt_sha256:crypto.createHash('sha256').update(systemPrompt).digest('hex'),
    model_definition_sha256:crypto.createHash('sha256').update(JSON.stringify(model)).digest('hex'),
    builtin_tools_enabled:false,extensions_loaded:false,host_context_imported:false,skills_loaded:false,
    tool_execution:'sequential',cache_warming:'off',auto_compaction:false,auto_retry:false,provider_max_retries:0,
    public_contract:config.pi_broker_contract,
    provider_http_attempts_observed:false,serialized_provider_payload_observed:false,
    resumed:!!resumeFile,pi_event_revision:config.pi_event_revision??null,
    pi_event_contract:config.pi_event_contract??null,pi_event_contract_sha256:config.pi_event_contract_sha256??null};
  if(!providedRuntime) {
    const expected=config.pi_pre_reservation_identity;
    const actual={schema:'foundry-pi-pre-reservation-v1',sdk_tree_sha256:identity.installation_tree.sha256,
      node_sha256:identity.node.sha256,provider:model.provider,model:model.id,api:model.api,
      effort:config.reasoning_effort,model_definition_sha256:manifest.model_definition_sha256,
      credential_access:false,provider_requests:0,model_requests:0};
    if(!expected||Object.keys(actual).some(key=>actual[key]!==expected[key])||Object.keys(expected).length!==Object.keys(actual).length)throw Error('Pi model/runtime changed after pre-reservation qualification');
  }
  const manifestPath=path.join(privateDir,'pi-adapter-manifest.json');
  if(resumeFile) {
    const previous=JSON.parse(fs.readFileSync(manifestPath,'utf8'));
    for(const key of ['source_closure','pre_reservation_identity','sdk_installation_tree_sha256','node_executable_sha256','model','provider','api','thinking_level','system_prompt_sha256','model_definition_sha256','pi_event_revision','pi_event_contract','pi_event_contract_sha256'])
      if(JSON.stringify(previous[key])!==JSON.stringify(manifest[key]))throw Error('Pi resume identity changed: '+key);
    if(!path.resolve(resumeFile).startsWith(path.resolve(agentDir)+path.sep))throw Error('Session escaped private Pi home');
  }else fs.writeFileSync(manifestPath,JSON.stringify(manifest,null,2)+'\n');
  const bridge=eventContract?new EventBridgeV2({config,privateDir,budget,resume:!!resumeFile,synthetic:!!providedRuntime,
    identity:{harness:'pi-sdk',version:identity.version,model:model.id,provider:model.provider,source_commit:config.source_commit??null,
      catalog_sha256:manifest.model_definition_sha256,source_closure_sha256:crypto.createHash('sha256').update(JSON.stringify(closure)).digest('hex'),event_revision:config.pi_event_revision}}):null;
  const emit=bridge?(type,data={})=>bridge.writer.emit(type,data):eventWriter(path.join(privateDir,'pi-events.jsonl'),{sdk_version:identity.version,model:model.id,provider:model.provider},budget);
  const tool={name:'exec_command',label:'Capsule command',description:'Execute a non-login shell command inside the isolated learner capsule. Native sources, coordinator files and network are denied.',
    parameters:ai.Type.Object({cmd:ai.Type.String(),workdir:ai.Type.Optional(ai.Type.String()),timeout_ms:ai.Type.Optional(ai.Type.Integer({minimum:1,maximum:120000}))}),
    executionMode:'sequential',execute:async(id,args,signal)=>{if(bridge)return bridge.tool(id,args,signal,execute);emit('tool_started',{correlation:{tool_call_id:id}});
      try{const result=await execute(args,signal);emit('tool_completed',{correlation:{tool_call_id:id},succeeded:!result.isError});return result}
      catch(error){emit('tool_failed',{correlation:{tool_call_id:id},error_type:error.constructor.name});throw error}}};
  let manager,created;
  try{manager=resumeFile?sdk.SessionManager.open(resumeFile,undefined,capsule):sdk.SessionManager.create(capsule,path.join(agentDir,'sessions'));
    created=await sdk.createAgentSession({cwd:capsule,agentDir,modelRuntime:runtime,model,
    thinkingLevel:config.reasoning_effort,tools:['exec_command'],customTools:[tool],resourceLoader:loader,settingsManager:settings,sessionManager:manager});}
  catch(original){throw cleanupPreserving(original,[()=>bridge?.close()]);}
  const {session,modelFallbackMessage}=created;
  session.agent.toolExecution='sequential';
  if(modelFallbackMessage||session.thinkingLevel!==config.reasoning_effort||JSON.stringify(session.getCallableToolNames())!==JSON.stringify(['exec_command'])) {
    const detail=JSON.stringify({effort:session.thinkingLevel,tools:session.getCallableToolNames(),modelFallbackMessage});
    const original=Error('Pi altered the pinned effort or callable tool contract: '+detail);
    throw cleanupPreserving(original,[()=>session.dispose(),()=>bridge?.close()]);
  }
  if(bridge)bridge.abort=()=>{session.abort().catch(error=>{(bridge.writer.failure.cleanup_errors??=[]).push(error.constructor.name)});};
  const original=runtime.streamSimple.bind(runtime);let requestId=null;
  const restoreV2=bridge?.wrap(runtime,model,()=>manager.getSessionId(),providedRuntime?null:()=>verifySourceClosure(config));
  if(!bridge)runtime.streamSimple=(requestModel,context,options)=>{const encoded=JSON.stringify(context);
    if(!providedRuntime)verifySourceClosure(config);
    if(requestModel.id!==model.id||requestModel.provider!==model.provider||requestModel.api!==model.api)throw Error('Provider/model routed outside the declared contract');
    requestId=crypto.randomUUID();
    emit('request_started',{correlation:{request_id:requestId,session_id:manager.getSessionId()},input_characters:encoded.length,input_utf8_bytes:Buffer.byteLength(encoded),
      context_sha256:crypto.createHash('sha256').update(encoded).digest('hex'),local_input_tokens:null,observer:'model-runtime-stream-boundary'});
    return original(requestModel,context,options);};
  const unsub=session.subscribe(event=>{
    if(bridge){bridge.observe(event,manager.getSessionId());return;}
    if(event.type==='message_end'&&event.message?.role==='assistant') {
      const usage=event.message.usage;
      const numericUsage=usage?Object.fromEntries(['input','output','cacheRead','cacheWrite','totalTokens'].filter(key=>typeof usage[key]==='number'&&Number.isFinite(usage[key])&&usage[key]>=0).map(key=>[key,usage[key]])):null;
      emit('request_completed',{correlation:{request_id:requestId,session_id:manager.getSessionId()},provider_usage:numericUsage,
        provider:event.message.provider,model:event.message.model,stop_reason:event.message.stopReason});
    }
    if(['auto_compaction_start','auto_compaction_end','auto_retry_start','auto_retry_end','agent_settled'].includes(event.type))emit(event.type);
  });
  return {session,manifest,emit,eventBridge:bridge,check:()=>bridge?.check(),finish:details=>bridge?.finish(details),
    observeCallbackFixture:event=>{if(!providedRuntime||!bridge)throw Error('Callbackfixture only in explicit synthetic v2 session');bridge.observe(event,manager.getSessionId(),{fixture:true});},
    dispose:()=>{let first=null;for(const cleanup of [()=>restoreV2?restoreV2():runtime.streamSimple=original,unsub,()=>session.dispose(),()=>bridge?.close()])try{cleanup()}catch(error){if(first)(first.cleanup_errors??=[]).push(error.constructor.name);else first=error;}if(first)throw first;}};
}
