/** Production entry point. Supervisor owns broker, budget, freeze and evaluation. */
import fs from 'node:fs';
import path from 'node:path';
import {createFoundrySession,sandboxExecutor,verifySourceClosure} from './adapter.mjs';
import {validateSelection} from './events-v2.mjs';
const args=process.argv.slice(2);if(args.length!==2||args[0]!=='--config')throw Error('Use --config <private run config>');
const config=JSON.parse(fs.readFileSync(args[1],'utf8'));
if(config.learner_backend!=='pi'||!['foundry-pi-adapter-v1','foundry-pi-adapter-event-v2.1'].includes(config.pi_adapter_revision)||config.status!=='reserved-ready')throw Error('Unreserved or undeclared Pi run');
validateSelection(config);
verifySourceClosure(config);
if(config.qualification_mode||config.pi_models_path!=null)throw Error('Qualification runtimes and custom registries are unavailable');
const privateDir=config.private_dir,capsule=config.capsule_dir;
const publicPython=JSON.parse(fs.readFileSync(path.join(privateDir,'learner-python-preflight.json'),'utf8'));
const status=()=>{try{return JSON.parse(fs.readFileSync(path.join(privateDir,'learner-status.json'),'utf8')).budget??null}catch{return null}};
const systemPrompt='You are a coding agent working in a bounded research capsule. Use the declared capsule tool to read AGENTS.md, RUN.md, GAME.md and TOOLS.md and carry out RUN.md. Do not seek coordinator data or simulator source.';
let adapter;let abortRequested=false;let originalError=null;
const abort=async()=>{abortRequested=true;await adapter?.session.abort();};
process.on('SIGTERM',abort);process.on('SIGINT',abort);
try {
  adapter=await createFoundrySession({config,capsule,privateDir,systemPrompt,
    execute:sandboxExecutor(config,capsule,publicPython),budget:status});
  if(abortRequested)await adapter.session.abort();
  else await adapter.session.prompt('Read AGENTS.md, RUN.md, GAME.md and TOOLS.md in this capsule and carry out RUN.md.');
  const last=adapter.session.messages.filter(m=>m.role==='assistant').at(-1);
  fs.writeFileSync(path.join(privateDir,'learner-final.txt'),adapter.session.getLastAssistantText()??'');
  fs.writeFileSync(path.join(privateDir,'pi-session-receipt.json'),JSON.stringify({schema:'foundry-pi-session-receipt-v1',
    session_file:adapter.session.sessionManager.getSessionFile(),stop_reason:last?.stopReason??null,aborted:abortRequested,
    usage:adapter.session.getSessionStats().tokens,gameplay_result_owned_by:'supervisor'},null,2)+'\n');
  adapter.check();adapter.finish({learner_status:abortRequested||last?.stopReason==='aborted'?'aborted':last?.stopReason==='error'?'failed':'completed',gameplay_status:'unknown',reporting_status:'succeeded'});
  if(abortRequested||last?.stopReason==='aborted')process.exitCode=130;
  else if(last?.stopReason==='error')process.exitCode=1;
}catch(error){originalError=error;throw error;}
finally{let cleanupError=null;for(const cleanup of [()=>adapter?.session.abort(),()=>adapter?.dispose()])try{await cleanup()}catch(error){if(originalError)(originalError.cleanup_errors??=[]).push(error.constructor.name);else if(cleanupError)(cleanupError.cleanup_errors??=[]).push(error.constructor.name);else cleanupError=error;}if(!originalError&&cleanupError)throw cleanupError;}
