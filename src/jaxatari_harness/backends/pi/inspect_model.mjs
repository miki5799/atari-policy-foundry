/** Read-only pre-reservation SDK/model qualification. No credentials or requests. */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {inspectRuntime} from './adapter.mjs';
const config=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
if(config.pi_models_path)throw Error('Custom model registries are not qualified in adapter v1');
const pin=inspectRuntime(config.pi_sdk_root);
const sdk=await import(path.join(pin.root,'dist/index.js'));const ai=await import(path.join(pin.root,'node_modules/@earendil-works/pi-ai/dist/index.js'));
const runtime=await sdk.ModelRuntime.create({credentials:new ai.InMemoryCredentialStore(),modelsPath:null,
  modelsStore:new ai.InMemoryModelsStore(),refreshOnCreate:false,allowModelNetwork:false});
const model=runtime.getModel(config.provider,config.model);
if(!model||model.id!==config.model||model.provider!==config.provider||sdk.isVirtualModel?.(model))throw Error('Pinned native Pi provider/model unavailable');
if(!ai.getSupportedThinkingLevels(model).includes(config.reasoning_effort))throw Error('Unsupported exact Pi effort; no silent clamping');
console.log(JSON.stringify({schema:'foundry-pi-pre-reservation-v1',sdk_tree_sha256:pin.installation_tree.sha256,
  node_sha256:pin.node.sha256,provider:model.provider,model:model.id,api:model.api,effort:config.reasoning_effort,
  model_definition_sha256:crypto.createHash('sha256').update(JSON.stringify(model)).digest('hex'),
  credential_access:false,provider_requests:0,model_requests:0}));
