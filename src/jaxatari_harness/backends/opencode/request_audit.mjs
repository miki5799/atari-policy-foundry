/** Capture the effective Responses body after OAuth/provider transformations.
 * Never reads or records request headers, cookies or credentials.
 */
import {mkdirSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {createHash, randomUUID} from 'node:crypto';

export function inspectResponseRequest(url, body, expectedTools, model = 'gpt-5.6-sol') {
  const endpoint = new URL(url);
  if (endpoint.hostname !== 'chatgpt.com' || endpoint.pathname !== '/backend-api/codex/responses')
    throw new Error('Research adapter requires the declared OpenAI OAuth Responses endpoint');
  if (!body || typeof body !== 'object' || Array.isArray(body))
    throw new Error('Responses request must have a JSON object body');
  if (body.model !== model)
    throw new Error('Responses model differs from the frozen research model');
  const names = (body.tools ?? []).map(item => {
    if (item.type !== 'function') throw new Error('Only declared function tools are allowed');
    const name = item.name ?? item.function?.name;
    if (typeof name !== 'string' || !expectedTools.includes(name))
      throw new Error('Responses request includes an undeclared tool');
    return name;
  });
  if (new Set(names).size !== names.length) throw new Error('Duplicate Responses tools');
  return {model: body.model, tool_names: names, reasoning: body.reasoning ?? null,
    full_catalog: [...names].sort().join('\n') === [...expectedTools].sort().join('\n'),
    note: names.length ? 'Effective outbound tool catalog' : 'No tools; may be a compaction request'};
}

export function installRequestAudit({directory, expectedTools, model = 'gpt-5.6-sol', effort = 'xhigh', maxRequests = Infinity}) {
  const key = Symbol.for('atari.opencode.responses.audit');
  if (globalThis[key]) return;
  const original = globalThis.fetch.bind(globalThis);
  if (maxRequests !== Infinity && (!Number.isInteger(maxRequests) || maxRequests < 1))
    throw new Error('Invalid diagnostic request limit');
  let dispatchedRequests = 0;
  mkdirSync(directory, {recursive: true, mode: 0o700});
  globalThis.fetch = async function auditedFetch(input, init) {
    const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;
    const endpoint = new URL(url);
    const method = String(init?.method ?? (input instanceof Request ? input.method : 'GET')).toUpperCase();
    if (method !== 'POST' || !/\/responses\/?$/.test(endpoint.pathname)) return original(input, init);
    let serialized;
    if (typeof init?.body === 'string') serialized = init.body;
    else if (init?.body instanceof Uint8Array) serialized = Buffer.from(init.body).toString('utf8');
    else if (input instanceof Request && init?.body === undefined) serialized = await input.clone().text();
    else throw new Error('Cannot audit effective Responses body; request refused before dispatch');
    const body = JSON.parse(serialized);
    const summary = inspectResponseRequest(url, body, expectedTools, model);
    if (body.reasoning?.effort !== effort) throw new Error("Responses reasoning differs from frozen effort");
    if (dispatchedRequests >= maxRequests)
      throw new Error('Declared game-free diagnostic request budget exhausted before dispatch');
    dispatchedRequests++;
    const id = randomUUID();
    const record = {id, at: new Date().toISOString(), endpoint: endpoint.origin + endpoint.pathname,
      body_sha256: createHash('sha256').update(serialized).digest('hex'), ...summary, body,
      scope: 'Actual JSON body at global fetch after provider/OAuth transforms; no request headers or credentials'};
    writeFileSync(join(directory, id + '.request.json'), JSON.stringify(record) + '\n', {mode: 0o600, flag: 'wx'});
    try {
      const result = await original(input, init);
      writeFileSync(join(directory, id + '.transport.json'), JSON.stringify({id, status: result.status,
        at: new Date().toISOString(), scope: 'HTTP response received; not proof the model stream completed'}) + '\n', {mode: 0o600, flag: 'wx'});
      return result;
    } catch (error) {
      // Preserve only the error class, never a provider response/header dump.
      writeFileSync(join(directory, id + '.transport.json'), JSON.stringify({id,
        error_class: error?.name ?? 'Error', at: new Date().toISOString()}) + '\n', {mode: 0o600, flag: 'wx'});
      throw error;
    }
  };
  globalThis[key] = true;
}
