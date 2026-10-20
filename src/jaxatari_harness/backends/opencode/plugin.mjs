import { spawn } from "node:child_process"
import { appendFileSync } from "node:fs"
import { pathToFileURL } from "node:url"

const settings = __TRANSPORT_SETTINGS__
let pending = Promise.resolve()
function rawShell(command, options = {}) {
  return new Promise((resolve, reject) => {
    const child = spawn(settings.python, ["-I", "-S", "-B", settings.adapter, "--tool", settings.descriptor], {
      env: { PATH: "/usr/bin:/bin", LANG: "C.UTF-8" }, stdio: ["pipe", "pipe", "pipe"],
    })
    let output = "", error = ""
    child.stdout.on("data", value => { output += value })
    child.stderr.on("data", value => { error += value })
    child.on("error", reject)
    child.on("close", code => {
      try { resolve(JSON.parse(output)) }
      catch { reject(new Error(`Sandbox adapter failed (${code}): ${error.slice(0, 2000)}`)) }
    })
    child.stdin.end(JSON.stringify({ command, ...options }))
  })
}
// A single queue covers native tools, shell tools and projection hooks.
function invokeSandboxShell(command, options = {}) {
  const result = pending.then(() => rawShell(command, options))
  pending = result.then(() => undefined, () => undefined)
  return result
}
export default async function ResearchPlugin(input) {
  const { installRequestAudit } = await import(pathToFileURL(settings.request_audit).href)
  installRequestAudit({ directory: settings.request_audit_dir, expectedTools: settings.tools, model: settings.model, effort: settings.effort })
  const extra = settings.extra_plugin
    ? await (await import(pathToFileURL(settings.extra_plugin).href)).default({ ...input, invokeSandboxShell, pythonExecutable: settings.python, contextProfile: settings.context_profile, bridgeContract: settings.bridge_contract, initialArtifactHashes: settings.initial_artifact_hashes })
    : {}
  const tool = {
    capsule_shell: {
      description: "Run a shell command in the isolated experiment capsule. Python/python3 and standard-library analysis are available. Commands are sequential; all processes are stopped when the call finishes. Use this to read instructions, edit policy and call the public environment. No outside files, networks, agents or credentials are accessible.",
      args: { command: { type: "string" }, timeout_ms: { type: "integer", minimum: 1, maximum: 120000 },
        max_output_chars: { type: "integer", minimum: 100, maximum: 100000 } },
      execute: async (args) => {
        const result = await invokeSandboxShell(args.command, { timeout_ms: args.timeout_ms, max_output_chars: args.max_output_chars })
        return { title: "Capsule shell", output: JSON.stringify(result), metadata: { exitCode: result.exitCode } }
      },
    },
    ...(extra.tool || {}),
  }
  if (JSON.stringify(Object.keys(tool).sort()) !== JSON.stringify([...settings.tools].sort()))
    throw new Error("Trusted plugin tool whitelist mismatch")
  const { tool: ignored, ...hooks } = extra
  return {
    ...hooks, tool,
    "tool.execute.before": async (event, output) => {
      if (!settings.tools.includes(event.tool)) throw new Error("Tool outside trusted sandbox whitelist")
      appendFileSync(settings.trace, JSON.stringify({ type: "tool.before", ...event, at: Date.now() }) + "\n")
      await hooks["tool.execute.before"]?.(event, output)
    },
    "chat.params": async (event, output) => {
      appendFileSync(settings.trace, JSON.stringify({ type: "chat.params", sessionID: event.sessionID,
        model: event.model.id, options: output.options, at: Date.now() }) + "\n")
      await hooks["chat.params"]?.(event, output)
    },
    "experimental.chat.system.transform": async (event, output) => {
      await hooks["experimental.chat.system.transform"]?.(event, output)
      appendFileSync(settings.trace, JSON.stringify({ type: "system", sessionID: event.sessionID, system: output.system, at: Date.now() }) + "\n")
    },
    "experimental.chat.messages.transform": async (event, output) => {
      await hooks["experimental.chat.messages.transform"]?.(event, output)
      appendFileSync(settings.trace, JSON.stringify({ type: "messages", messages: output.messages, at: Date.now() }) + "\n")
    },
  }
}
