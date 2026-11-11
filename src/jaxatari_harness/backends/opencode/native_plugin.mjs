/** Native presentation of the same public client and sandbox as capsule_shell. */
const quote = value => "'" + String(value).replaceAll("'", "'\\''") + "'";

export default function NativeTools({invokeSandboxShell, operations}) {
  const tool = {};
  for (const [op, methods] of Object.entries(operations)) {
    const methodsText = methods.filter(method => method !== null).join(", ");
    tool["lab_" + op] = {
      description: `Public ${op} request. ${methodsText ? "Methods: " + methodsText + ". " : ""}See TOOLS.md. For policy tests pass policy, train ("all" or IDs), validation, decisions and workers as in lab.test.`,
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
        return {title: op, output: result.output + note,
          metadata: {exitCode: result.exitCode, timedOut: result.timedOut, truncated: result.truncated}};
      },
    };
  }
  return {tool};
}
