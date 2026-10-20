/** Direct SDK observations; stream-result object identity binds message_end. */
import crypto from 'node:crypto';
import {EventWriterV2,sdkUsage} from './events-v2.mjs';

export class EventBridgeV2 {
  constructor(options){this.writer=new EventWriterV2(options);this.synthetic=!!options.synthetic;this.active=null;this.results=new WeakMap();this.abort=null;}
  check(){this.writer.check();}
  failed(error){const failure=this.writer.poison(error);try{this.abort?.()}catch(cleanup){(failure.cleanup_errors??=[]).push(cleanup.constructor.name)}return failure;}
  begin(model,context,sessionId){
    this.check();if(this.active)throw this.failed(Error('Overlapping or missing SDK request completion'));
    const lease=this.writer.admit(2),encoded=JSON.stringify(context);
    const active={id:crypto.randomUUID(),sessionId,model:model.id,provider:model.provider,lease,completed:false};this.active=active;
    this.writer.emit('request_started',{correlation:{request_id:active.id,session_id:sessionId},details:{input_characters:encoded.length,input_utf8_bytes:Buffer.byteLength(encoded),context_sha256:crypto.createHash('sha256').update(encoded).digest('hex'),local_input_tokens:null}},lease);
    return active;
  }
  failRequest(active,error){
    if(active.completed)return;active.completed=true;if(this.active===active)this.active=null;
    try{this.writer.emit('request_failed',{correlation:{request_id:active.id,session_id:active.sessionId},details:{succeeded:false,error_type:error.constructor.name}},active.lease)}catch(logError){this.failed(logError)}
  }
  wrap(runtime,model,sessionId,verify){
    const original=runtime.streamSimple,bridge=this;
    const wrapped=function(requestModel,context,options){
      bridge.check();verify?.();
      if(requestModel.id!==model.id||requestModel.provider!==model.provider||requestModel.api!==model.api)throw Error('Provider/model outside declared Pi contract');
      const active=bridge.begin(requestModel,context,sessionId());let response;
      try{response=original.call(runtime,requestModel,context,options)}catch(error){bridge.failRequest(active,error);throw error;}
      return { [Symbol.asyncIterator]:()=>response[Symbol.asyncIterator](),
        result:async()=>{try{const message=await response.result();if(message&&typeof message==='object')bridge.results.set(message,active);return message}catch(error){bridge.failRequest(active,error);throw error}}};
    };
    runtime.streamSimple=wrapped;
    return ()=>{if(runtime.streamSimple!==wrapped)throw Error('Pi stream wrapper ownership changed');runtime.streamSimple=original;};
  }
  observe(event,sessionId,{fixture=false}={}){
    if(this.writer.failure)return;
    const observation=fixture?'callback_fixture':'direct';
    try{
      if(event.type==='message_end'&&event.message?.role==='assistant'){
        const message=event.message,active=this.results.get(message);
        const matches=active&&!active.completed&&this.active===active&&active.sessionId===sessionId&&active.model===message.model&&active.provider===message.provider;
        const details={succeeded:message.stopReason!=null?!['aborted','error'].includes(message.stopReason):null,stop_reason:message.stopReason??null};
        if(matches){active.completed=true;this.active=null;this.writer.emit('request_completed',{observation,correlation:{request_id:active.id,session_id:sessionId},reported_usage:sdkUsage(message.usage,this.synthetic),details},active.lease)}
        else this.writer.emit('request_end_unattributed',{observation,correlation:{session_id:sessionId},reported_usage:sdkUsage(message.usage,this.synthetic),details:{...details,correlation_status:active?.completed?'duplicate_or_late':'unavailable_object_identity'}});
      }else if(['auto_compaction_start','auto_compaction_end','auto_retry_start','auto_retry_end','agent_settled'].includes(event.type)){
        const type={auto_compaction_start:'compaction_started',auto_compaction_end:'compaction_completed',auto_retry_start:'retry_started',auto_retry_end:'retry_completed'}[event.type]??event.type;
        this.writer.emit(type,{observation,correlation:{session_id:sessionId}});
      }
    }catch(error){this.failed(error)}
  }
  async tool(id,args,signal,execute){
    this.check();const lease=this.writer.admit(2);this.writer.emit('tool_started',{correlation:{tool_call_id:id}},lease);
    try{
      const result=await execute(args,signal);
      try{this.writer.emit('tool_completed',{correlation:{tool_call_id:id},details:{succeeded:!result.isError}},lease)}catch(error){this.failed(error)}
      return result; // Preserve known effect/result even if only telemetry failed.
    }catch(original){
      try{this.writer.emit('tool_failed',{correlation:{tool_call_id:id},details:{error_type:original.constructor.name,succeeded:false}},lease)}catch(logError){this.failed(logError);(original.telemetry_cleanup_errors??=[]).push(logError.constructor.name)}
      throw original;
    }
  }
  finish(details){this.writer.finish(details);}
  close(){this.writer.close();}
}
