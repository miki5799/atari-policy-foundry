/** Bounded metadata only. This is neither a tool-effect journal nor O17 recovery. */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';

export const REVISION='foundry-pi-events-v2.1';
export const ADAPTER_REVISION='foundry-pi-adapter-event-v2.1';
const PROCESS_CLOCK=crypto.randomUUID();
const PROCESS_ORIGIN=process.hrtime.bigint();
const METRICS=['input_tokens','uncached_input_tokens','cached_input_tokens','cache_write_input_tokens','output_tokens','reasoning_output_tokens','total_tokens'];
const BUDGET=['charged_native_frames','completed_native_frames','execution_observed_native_frames','uncertain_charged_native_frames','uncertain_settled_native_frames','uncertain_reserved_native_frames','uncheckpointed_settled_native_frames','native_frame_budget','public_history_native_frames','public_history_bytes','seconds_remaining','wall_deadline_unix'];
const DETAILS=new Set(['source_line','native_type','native_item_type','execution_status','exit_code','succeeded','error_type','http_status','reason','next_attempt','input_characters','input_utf8_bytes','before_characters','after_characters','before_utf8_bytes','after_utf8_bytes','context_sha256','local_input_tokens','commit_scope','outcome','resumed','stop_reason','state','learner_status','gameplay_status','reporting_status','primary_failure','correlation_status']);
const CORRELATION=new Set(['request_id','attempt','session_id','tool_call_id','item_id']);
const BOUNDARIES=new Set(['native_cli','sdk_call','http_attempt','broker_dispatch','explicit_projection','coordinator_run']);
const ORIGINS=new Set(['unobserved','native_cli_turn','native_cli_synthetic','sdk_synthetic','sdk_reported','transport_synthetic','transport_reported']);
export const stable=value=>JSON.stringify(value,(_key,v)=>v&&typeof v==='object'&&!Array.isArray(v)?Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v);
export const digest=value=>crypto.createHash('sha256').update(value).digest('hex');
const boundedText=value=>typeof value==='string'&&value.length<=160&&!value.includes('\n');
const integer=value=>Number.isSafeInteger(value)&&value>=0;

export function profile({log_bytes=64*1024**2,event_slots=Math.floor(log_bytes/16384),streams=16}={}) {
  if(!Number.isSafeInteger(log_bytes)||log_bytes<3*16384||log_bytes>1024**3||!Number.isSafeInteger(event_slots)||event_slots<3||event_slots>Math.floor(log_bytes/16384)||!Number.isSafeInteger(streams)||streams<1||streams>64)throw Error('Explicit bounded Pi event quota required');
  return {schema:'foundry-pi-event-storage-v1',log_bytes,event_slots,streams,max_event_bytes:16384,control_bytes:65536,
    archive_reserve_bytes:Math.ceil(log_bytes*9/8)+1024**2,admission:'nonrefundable-worst-case-event-slots',
    reopen:'orderly-closed-writer-only-crash-owner-unknown-refused',scope:'metadata-only-SDK-session-tool-output-and-other-run-storage-excluded'};
}
export function validateSelection(config) {
  const selected=config.pi_event_contract;
  if(!selected) {
    if(config.pi_event_revision!=null||config.pi_event_contract_sha256!=null||config.pi_adapter_revision===ADAPTER_REVISION)throw Error('Incomplete Pi event selection');
    return null;
  }
  if(config.pi_event_revision!==REVISION||config.pi_adapter_revision!==ADAPTER_REVISION||stable(selected)!==stable(profile(selected))||config.pi_event_contract_sha256!==digest(stable(selected)))throw Error('Pi event revision/profile identity changed');
  return selected;
}
function noAlias(file) {if(fs.existsSync(file)&&fs.lstatSync(file).isSymbolicLink())throw Error('Pi telemetry alias refused');}
function checkedPrivate(privateDir) {
  if(fs.realpathSync(privateDir)!==path.resolve(privateDir))throw Error('Canonical private Pi telemetry authority required');
  const directory=path.join(privateDir,'pi-events-v2');noAlias(directory);return directory;
}
function checkRecord(record,contract,runId,identityHash) {
  if(Object.keys(record).sort().join(',')!==['schema','run_id','identity_sha256','contract','contract_sha256','admitted_slots','streams','poisoned'].sort().join(',')||!/^[0-9a-f]{64}$/.test(identityHash))throw Error('Unexpected Pi telemetry control fields');
  if(record.schema!=='foundry-pi-event-budget-v1'||record.run_id!==runId||record.identity_sha256!==identityHash||stable(record.contract)!==stable(contract)||record.contract_sha256!==digest(stable(contract)))throw Error('Original Pi event identity/profile changed');
  if(!integer(record.streams)||record.streams>contract.streams||!integer(record.admitted_slots)||record.admitted_slots>contract.event_slots)throw Error('Invalid monotone Pi event budget');
  if(record.poisoned!==false)throw Error('Prior Pi telemetry failure requires separate diagnosis');
  return record;
}
function disk(directory,contract) {
  const log=path.join(directory,'events.jsonl');noAlias(log);
  const used=fs.existsSync(log)?fs.statSync(log).size:0;
  if(used>contract.log_bytes)throw Error('Pi metadata physical quota exceeded');
  let existing=directory;while(!fs.existsSync(existing))existing=path.dirname(existing);
  const space=fs.statfsSync(existing),free=space.bavail*space.bsize;
  const required=contract.log_bytes-used+contract.control_bytes+contract.archive_reserve_bytes;
  if(free<required)throw Error('Insufficient current Pi telemetry/archive headroom');
  return {required_free_bytes:required,observed_free_bytes:free,exclusive_host_reservation:false};
}
function readState(directory,contract) {
  const state=path.join(directory,'budget.json');noAlias(state);
  if(!fs.existsSync(state)||!fs.statSync(state).isFile()||fs.statSync(state).size>Math.floor((contract.control_bytes-4096)/2))throw Error('Original bounded Pi event budget missing');
  return JSON.parse(fs.readFileSync(state,'utf8'));
}
export function preflight(config,privateDir,{resume=false}={}) {
  const selected=validateSelection(config);if(!selected)return null;
  const directory=checkedPrivate(privateDir);const capacity=disk(directory,selected);
  if(fs.existsSync(directory)) {
    if(!resume)throw Error('Pi telemetry exists; explicit reopen required');
    if(fs.existsSync(path.join(directory,'writer.json')))throw Error('Old Pi writer ownership unknown or live; no automatic takeover');
    if(fs.existsSync(path.join(directory,'budget.tmp')))throw Error('Unresolved prior Pi event control write');
    const record=readState(directory,selected);checkRecord(record,selected,config.run_id,record.identity_sha256);
    if(!integer(record.streams)||record.streams>=selected.streams||!integer(record.admitted_slots)||record.admitted_slots+3>selected.event_slots)throw Error('No Pi telemetry reopen lifecycle quota');
  }else if(resume)throw Error('Missing original Pi telemetry state');
  return capacity;
}
export class TelemetryFailure extends Error {
  constructor(original){super('Pi metadata stream failed ('+original.constructor.name+'); further work refused',{cause:original});this.original_error=original;}
}
class Lease {
  constructor(writer,count){this.writer=writer;this.remaining=count;}
  consume(writer){if(this.writer!==writer||this.remaining<1)throw Error('Pi event pre-admission exhausted');this.remaining--;}
}
export function writeControlDescriptor(descriptor,data,operations=fs){
  let original=null;
  try{operations.writeFileSync(descriptor,data);operations.fsyncSync(descriptor)}
  catch(error){original=error;throw error;}
  finally{try{operations.closeSync(descriptor)}catch(error){if(original)(original.cleanup_errors??=[]).push(error.constructor.name);else throw error;}}
}
export class EventWriterV2 {
  constructor({config,privateDir,identity,budget=()=>null,resume=false}) {
    this.selected=validateSelection(config);if(!this.selected)throw Error('Explicit Pi v2 selection required');
    preflight(config,privateDir,{resume});this.directory=checkedPrivate(privateDir);this.budget=budget;this.runId=config.run_id;
    if(!boundedText(this.runId))throw Error('Bounded Pi run identity required');
    this.identity=Object.fromEntries(['harness','version','model','provider','source_commit','catalog_sha256'].map(key=>[key,identity[key]??null]));
    this.identity.identity_sha256=digest(stable(identity));
    if(Object.values(this.identity).some(v=>v!==null&&!boundedText(v)))throw Error('Bounded Pi runtime identity required');
    this.stream=crypto.randomUUID();this.sequence=0;this.owner=stable({stream_id:this.stream,clock_id:PROCESS_CLOCK});this.failure=null;this.closed=false;this.ownerHeld=false;
    if(!fs.existsSync(this.directory))fs.mkdirSync(this.directory,{mode:0o700});
    try {
      fs.writeFileSync(path.join(this.directory,'writer.json'),this.owner,{flag:'wx',mode:0o600});this.ownerHeld=true;
      this.record=resume?checkRecord(readState(this.directory,this.selected),this.selected,this.runId,this.identity.identity_sha256):{schema:'foundry-pi-event-budget-v1',run_id:this.runId,identity_sha256:this.identity.identity_sha256,contract:this.selected,contract_sha256:digest(stable(this.selected)),admitted_slots:0,streams:0,poisoned:false};
      if(this.record.streams>=this.selected.streams)throw Error('Pi event stream quota exhausted');
      this.record.streams++;this.save();this.lifecycle=this.admit(3);
      this.emit('session_started',{boundary:'sdk_call',details:{resumed:resume}},this.lifecycle);
    }catch(error){if(this.ownerHeld)this.releaseOwner(error);throw error;}
  }
  verifyOwner(){noAlias(path.join(this.directory,'writer.json'));if(this.closed||fs.realpathSync(this.directory)!==this.directory||fs.readFileSync(path.join(this.directory,'writer.json'),'utf8')!==this.owner)throw Error('Pi event writer authority changed');}
  save(){
    const data=stable(this.record);if(Buffer.byteLength(data)>Math.floor((this.selected.control_bytes-4096)/2))throw Error('Pi telemetry control quota exceeded');
    const temporary=path.join(this.directory,'budget.tmp');let original=null,created=false;noAlias(path.join(this.directory,'budget.json'));
    try{const fd=fs.openSync(temporary,fs.constants.O_WRONLY|fs.constants.O_CREAT|fs.constants.O_EXCL|fs.constants.O_NOFOLLOW,0o600);created=true;writeControlDescriptor(fd,data);fs.renameSync(temporary,path.join(this.directory,'budget.json'));}
    catch(error){original=error;throw error;}
    finally{try{if(created&&fs.existsSync(temporary))fs.unlinkSync(temporary)}catch(error){if(original)(original.cleanup_errors??=[]).push(error.constructor.name);else throw error;}}
  }
  check(){if(this.failure)throw this.failure;if(this.closed)throw Error('Pi event writer closed');}
  poison(error){
    if(!this.failure){this.failure=new TelemetryFailure(error);try{this.verifyOwner();this.record.poisoned=true;this.record.failure_type=error.constructor.name;this.save()}catch(cleanup){(this.failure.cleanup_errors??=[]).push(cleanup.constructor.name);this.retainOwner=true;}}
    return this.failure;
  }
  admit(count){
    this.check();try{this.verifyOwner();if(!Number.isSafeInteger(count)||count<1||this.record.admitted_slots+count>this.selected.event_slots)throw Error('Independent Pi event slot quota exhausted');disk(this.directory,this.selected);this.record.admitted_slots+=count;this.save();return new Lease(this,count)}catch(error){throw this.poison(error)}
  }
  emit(type,{boundary='sdk_call',observation='direct',correlation={},reported_usage=null,details={}}={},lease=null){
    this.check();try {
      if(!boundedText(type)||!boundedText(observation)||!BOUNDARIES.has(boundary))throw Error('Bounded observed Pi event boundary required');
      if(Object.keys(correlation).some(key=>!CORRELATION.has(key))||Object.values(correlation).some(v=>!boundedText(v)&&!integer(v)))throw Error('Only bounded Pi correlation identities allowed');
      if(Object.keys(details).some(key=>!DETAILS.has(key))||Object.values(details).some(v=>v!==null&&typeof v!=='boolean'&&!boundedText(v)&&!(typeof v==='number'&&Number.isFinite(v))))throw Error('Only whitelisted scalar Pi metadata allowed');
      const rawBudget=this.budget()??{},budget=Object.fromEntries([...BUDGET].sort().map(k=>{const v=rawBudget[k];if(typeof v==='number'&&(!Number.isFinite(v)||v<0))throw Error('Invalid Pi budget metadata');return [k,typeof v==='number'?v:null]}));
      const usage=reported_usage??{origin:'unobserved',metrics:Object.fromEntries(METRICS.map(key=>[key,null]))};
      if(!ORIGINS.has(usage.origin)||Object.keys(usage).sort().join(',')!=='metrics,origin'||Object.keys(usage.metrics).sort().join(',')!==[...METRICS].sort().join(',')||Object.values(usage.metrics).some(v=>v!==null&&!integer(v)))throw Error('Typed Pi usage provenance required');
      const now={unix_ns:Date.now()*1e6,monotonic_ns:Number(process.hrtime.bigint()-PROCESS_ORIGIN),clock_id:PROCESS_CLOCK};
      const event={schema:'foundry-event-v2',run_id:this.runId,stream_id:this.stream,sequence:this.sequence+1,type,boundary,observation,runtime:this.identity,recorded_clock:now,event_clock:now,correlation,budget,usage,source_ref:null,details};
      const bytes=Buffer.from(JSON.stringify(event)+'\n');if(bytes.length>this.selected.max_event_bytes)throw Error('Pi event byte ceiling exceeded');
      const admission=lease??this.admit(1);admission.consume(this);this.verifyOwner();const file=path.join(this.directory,'events.jsonl');noAlias(file);
      if((fs.existsSync(file)?fs.statSync(file).size:0)+bytes.length>Math.min(this.selected.log_bytes,this.record.admitted_slots*this.selected.max_event_bytes))throw Error('Pi event physical admission exceeded');
      const fd=fs.openSync(file,fs.constants.O_WRONLY|fs.constants.O_APPEND|fs.constants.O_CREAT|fs.constants.O_NOFOLLOW,0o600);let original=null;
      try{for(let offset=0;offset<bytes.length;){const written=fs.writeSync(fd,bytes,offset);if(written<=0)throw Error('Incomplete Pi event write');offset+=written;}}
      catch(error){original=error;throw error;}
      finally{try{fs.closeSync(fd)}catch(error){if(original)(original.cleanup_errors??=[]).push(error.constructor.name);else throw error;}}
      this.sequence++;return event;
    }catch(error){throw this.poison(error)}
  }
  finish(details={}){if(!this.failure)this.emit('learner_finished',{boundary:'coordinator_run',details},this.lifecycle);}
  releaseOwner(original=null){try{if(fs.readFileSync(path.join(this.directory,'writer.json'),'utf8')!==this.owner)throw Error('Pi writer ownership changed at close');fs.unlinkSync(path.join(this.directory,'writer.json'));this.ownerHeld=false;}catch(error){if(original)(original.cleanup_errors??=[]).push(error.constructor.name);else throw error;}}
  close(){if(this.closed)return;let original=null;try{if(!this.failure)this.emit('session_closed',{boundary:'sdk_call'},this.lifecycle)}catch(error){original=error;throw error}finally{try{if(!this.retainOwner&&this.ownerHeld)this.releaseOwner(original??this.failure)}finally{this.closed=true;}}}
  snapshot(){return {admitted_slots:this.record.admitted_slots,streams:this.record.streams,poisoned:!!this.failure,unused_slots_refunded:false};}
}
export function sdkUsage(raw,synthetic){
  const mapping={input:'uncached_input_tokens',cacheRead:'cached_input_tokens',cacheWrite:'cache_write_input_tokens',output:'output_tokens',totalTokens:'total_tokens'};
  const metrics=Object.fromEntries(METRICS.map(key=>[key,null]));for(const [key,target] of Object.entries(mapping))if(integer(raw?.[key]))metrics[target]=raw[key];
  return {origin:raw?(synthetic?'sdk_synthetic':'sdk_reported'):'unobserved',metrics};
}
