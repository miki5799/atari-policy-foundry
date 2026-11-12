/** Native presentation of the same public client and sandbox as capsule_shell. */
const quote = value => "'" + String(value).replaceAll("'", "'\\''") + "'";

const identifier = value => typeof value === "string" && /^[A-Za-z0-9:_-]{1,80}$/.test(value);
const budgetFields = ["seconds_remaining", "native_frame_budget", "charged_native_frames", "completed_native_frames"];

function rememberPublicResult(snapshot, op, request, result, operations) {
  if (result.exitCode !== 0 || result.timedOut || result.truncated) return;
  let data;
  try { data = JSON.parse(result.output); }
  catch { return; }
  if (!data || typeof data !== "object") return;

  const budget = op === "status" ? data : data.budget;
  if (budget && typeof budget === "object") {
    const fields = budgetFields.filter(key => Number.isFinite(budget[key]));
    if (fields.length) snapshot.budget = Object.fromEntries(fields.map(key => [key, budget[key]]));
  }
  if (operations.evaluation?.includes("result") && op === "evaluation" && identifier(data.job)) {
    snapshot.evaluation = {job: data.job, details: "lab_evaluation with method=result"};
    if (identifier(data.status)) snapshot.evaluation.status = data.status;
  }
  if (operations.experiment?.includes("history")) {
    const page = op === "experiment" && request.method === "history";
    const episode = Array.isArray(data.episodes) && data.episodes.find(row => identifier(row?.history));
    const history = page ? request.history : data.history ?? episode?.history;
    if (identifier(history)) {
      snapshot.history = {history, details: "reports.history_page(history, start=next_start or 0)"};
      if (page && Number.isSafeInteger(data.next_start)) snapshot.history.next_start = data.next_start;
    }
  }
  if (operations.research?.includes("context")) {
    const id = op === "research" ? data.id : data.research_receipt;
    if (identifier(id)) snapshot.journal = {id, details: "lab_research with method=context"};
  }
}

export default function NativeTools({invokeSandboxShell, operations, contextView = "off"}) {
  const snapshot = contextView === "snapshot" ? {} : null;
  const tool = {};
  for (const [op, methods] of Object.entries(operations)) {
    const methodsText = methods.filter(method => method !== null).join(", ");
    tool["lab_" + op] = {
      description: `Public ${op} request. ${methodsText ? "Methods: " + methodsText + ". " : ""}See TOOLS.md. For policy tests pass policy, train ("all" or IDs), validation, fresh (episode count), decisions and workers as in lab.test.`,
      args: {request: {type: "string", description: "JSON object with the public request fields."}},
      async execute({request}) {
        const data = JSON.parse(request);
        const method = data.method ?? null;
        if (!methods.includes(method)) throw new Error("Unavailable public method");
        const policyTest = op === "evaluate" || (op === "evaluation" && method === "submit");
        let command;
        if (policyTest) {
          const args = ["python", "lab.py", "test"];
          if (data.policy != null) args.push("--policy", data.policy);
          if (data.fresh != null) args.push("--fresh", data.fresh);
          if (data.validation === true) args.push("--validation");
          if (data.train === "all") args.push("--train", "all");
          else if (Array.isArray(data.train)) args.push("--train", ...data.train);
          if (data.decisions != null) args.push("--decisions", data.decisions);
          if (data.workers != null) args.push("--workers", data.workers);
          command = args.map(quote).join(" ");
        } else {
          command = "python lab.py rpc " + quote(JSON.stringify({...data, op}));
        }
        const result = await invokeSandboxShell(command, {timeout_ms: 120000, max_output_chars: 60000});
        const note = result.timedOut ? "\nRequest may still be running. Check the mailbox before resubmitting." : "";
        let context = "";
        if (snapshot) {
          rememberPublicResult(snapshot, op, data, result, operations);
          context = "Public context snapshot (last observed in native tool results):\n"
            + JSON.stringify(snapshot) + "\n\nTool result:\n";
        }
        return {title: op, output: context + result.output + note,
          metadata: {exitCode: result.exitCode, timedOut: result.timedOut, truncated: result.truncated}};
      },
    };
  }
  return {tool};
}
