/** Public-only structural selection. No scoring, gameplay advice or hidden reads. */
export const CONTEXT_INSTRUCTION = 'Public research snapshots are appended to tool results. They contain your own claims, not verified scientific conclusions. Budgets are timestamped snapshots. Retrieve full or older records with research context and an id. The broker owns evidence provenance and exact-source submission. Read RUN.md and TOOLS.md for the contract.';
export function projectContext(envelope, profile = 'full') {
  if (profile === 'full' || !envelope?.ok) return envelope;
  const state = envelope.result;
  if (!state || typeof state !== 'object') return {unavailable: true};
  const hypotheses = state.hypotheses ?? [];
  const selected = [...hypotheses.filter(h => h.state === 'open'), ...hypotheses.filter(h => h.state !== 'open').slice(-2)];
  return {
    contract: state.contract, budget: state.budget,
    hypotheses: selected.map(h => {
      const keys = h.state === 'open' ? ['id','state','hypothesis','prediction','test'] : ['id','state','observed','revision','evidence_refs'];
      return Object.fromEntries(keys.filter(k => h[k] !== undefined).map(k => [k, h[k]]));
    }),
    receipts: (state.receipts ?? []).filter(r => r.measured).slice(-4)
      .map(({id, operation, method, execution_sequence}) => ({id, operation, method, execution_sequence})),
    candidates: (state.candidates ?? []).slice(-3).map(c => ({sha256:c.sha256,
      evidence:c.evidence.map(({fold, complete, reference, outcomes}) => ({fold, complete, reference, outcomes}))})),
    accepted: state.accepted, journal_records: state.journal_records,
    omitted: {recent_hypotheses: hypotheses.length - selected.length, recent_candidates: Math.max(0, (state.candidates?.length ?? 0) - 3)},
    note: 'Partial overview of recent records; older open hypotheses can be outside the source window. Retrieve details or older records by id. Omission is not negative evidence.',
  };
}

// Integrated Journal source, distinct from the 2722a5b full/compact treatment:
// 73f2f88fbcb489520164a4e1b375e27313593260:
// research/jaxatari/scaffolds/opencode_integration/plugin.mjs
// Source SHA-256: 19ff1e6d0816f2795eb2643f3f7662ad0a2ebf7e9162e44efd8ca5c461805b12
// Adaptation: extract public-only hooks and tool description for explicit routing.
export const INTEGRATED_RESEARCH_DESCRIPTION = 'Record and retrieve the broker-owned research journal or request exact-candidate accepted submission. Pass request with op="research", method="declare" (hypothesis,prediction,test), "result" (id,observed,revision,evidence_refs), "context" (optional id), or "submit" (policy capsule-relative path,rationale,unresolved,next_experiments). See RUN.md/TOOLS.md. No game frames are added by bookkeeping. Only an accepted submit ends learning.';

export function integratedContextHooks(invokeBridge) {
  let projection = null;
  const refresh = async () => {
    try {
      const result = await invokeBridge('research_extension', {op:'research', method:'context'});
      projection = result.exitCode === 0 && !result.truncated ? JSON.parse(result.output)
        : {unavailable:true, note:'Use research with op=research, method=context; the supervisor still owns the deadline.'};
    } catch {
      projection = {unavailable:true, note:'Evidence context refresh failed; retrieve it explicitly. Do not invent missing evidence.'};
    }
  };
  return {
    'tool.execute.after': async () => { await refresh(); },
    'experimental.chat.system.transform': async (_input, output) => {
      if (projection === null) await refresh();
      output.system.push('Current public research journal. Claims and revisions are your own; the broker verifies ordering, budget and source provenance only. Context is a snapshot; retrieve a full record by id if needed. ' + JSON.stringify(projection));
    },
    'experimental.session.compacting': async (_input, output) => {
      await refresh();
      output.context.push('Preserve the selected candidate hash, open hypotheses, measured receipt IDs and explicit submission status. Do not infer outcomes from missing excerpts. ' + JSON.stringify(projection));
    },
  };
}
