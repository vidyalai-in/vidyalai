// fixbot in TypeScript: the same agent core as fixbot.py, on @anthropic-ai/claude-agent-sdk.
// Usage: node fixbot.mts WORKDIR PROMPT_FILE SETTINGS_JSON_FILE AUDIT_JSONL OUT_PREFIX
// Runs with whatever login the `claude` CLI has (or ANTHROPIC_API_KEY). The caller cleans process.env.
import { query, tool, createSdkMcpServer } from "@anthropic-ai/claude-agent-sdk";
import { z } from "zod";
import { spawn } from "node:child_process";
import { appendFileSync, readFileSync, writeFileSync, existsSync, statSync, realpathSync } from "node:fs";
import { join, resolve } from "node:path";

const [wd, promptFile, settingsFile, audit, outPrefix] = process.argv.slice(2);
const agentDir = new URL("../agent/", import.meta.url).pathname;
const APPEND = readFileSync(join(agentDir, "append_prompt.md"), "utf8");
const SCHEMA = JSON.parse(readFileSync(join(agentDir, "schema.json"), "utf8"));
const DENY = /\bpip3?\s+install\b|\bcurl\b|\bwget\b|\bgit\s+push\b/;
const log = (rec: object) => appendFileSync(audit, JSON.stringify({ ts: Date.now() / 1000, ...rec }) + "\n");

function checkPaths(paths: string[]): string | null {
  for (const p of paths) {
    if (!p || /[*?\[\]]/.test(p)) return `not allowed (no globs): '${p}'`;
    const f = resolve(wd, p.split("::")[0]);
    if (!f.startsWith(realpathSync(wd) + "/") || !existsSync(f) || !statSync(f).isFile())
      return `not a test file inside the repository: '${p}'`;
  }
  return null;
}

function bwrap(paths: string[]): string[] {  // same sandbox as fixbot.py: no network, /home and /tmp hidden
  const env = process.env, venv = env.VIRTUAL_ENV!;
  return ["--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/home", "--tmpfs", "/tmp",
    "--ro-bind", venv, venv, "--bind", wd, wd, "--unshare-net", "--unshare-pid", "--die-with-parent",
    "--new-session", "--clearenv", "--chdir", wd,
    "--setenv", "PATH", env.PATH!, "--setenv", "VIRTUAL_ENV", venv, "--setenv", "PYTHONPATH", env.PYTHONPATH!,
    "--setenv", "HOME", wd, "--setenv", "LANG", "C.UTF-8",
    "--", `${venv}/bin/python`, "-m", "pytest", "-q", "-p", "no:cacheprovider", ...paths];
}

const runTests = tool("run_tests",
  "Run pytest on 1 to 5 named test files or pytest node ids, given relative to the repository root (for example tests/test_x.py or tests/test_x.py::TestY::test_z). No globs and no directories. Runs offline with a 300-second limit; returns the exit code and the last 60 lines of output.",
  { paths: z.array(z.string()).min(1).max(5) },
  async ({ paths }) => {
    const err = checkPaths(paths);
    if (err) return { content: [{ type: "text", text: err }], isError: true };
    return await new Promise((done) => {
      const p = spawn("bwrap", bwrap(paths));
      let out = "";
      p.stdout.on("data", (d) => (out += d)); p.stderr.on("data", (d) => (out += d));
      const timer = setTimeout(() => p.kill("SIGKILL"), 300_000);
      p.on("close", (code) => {
        clearTimeout(timer);
        const tail = out.split("\n").slice(-60).join("\n");
        done({ content: [{ type: "text", text: `exit code ${code ?? "timeout"}\n${tail}` }] });
      });
    });
  });

const t0 = performance.now();
let tInit: number | null = null, tFirst: number | null = null;
const stream: object[] = [];
let error: string | null = null;
try {
  for await (const msg of query({
    prompt: readFileSync(promptFile, "utf8"),
    options: {
      model: "claude-haiku-5-5", permissionMode: "acceptEdits", maxTurns: 40, cwd: wd,
      systemPrompt: { type: "preset", preset: "claude_code", append: APPEND },
      settingSources: ["project"], strictMcpConfig: true, persistSession: false,
      mcpServers: { lab: createSdkMcpServer({ name: "lab", tools: [runTests] }) },
      hooks: { PreToolUse: [{ hooks: [async (input: any) => {
        const cmd = input.tool_name === "Bash" ? String(input.tool_input?.command ?? "") : "";
        const deny = DENY.test(cmd);
        log({ event: "PreToolUse", tool: input.tool_name, input: input.tool_input, decision: deny ? "deny" : "pass" });
        return deny ? { hookSpecificOutput: { hookEventName: "PreToolUse", permissionDecision: "deny",
          permissionDecisionReason: "fixbot policy: no package installs, downloads or pushes (there is no network). Work with what is installed." } } : {};
      }] }] },
      canUseTool: async (name, input) => {
        log({ event: "can_use_tool", tool: name, input, decision: "allow" });
        return { behavior: "allow", updatedInput: input };
      },
      outputFormat: { type: "json_schema", schema: SCHEMA },
      settings: readFileSync(settingsFile, "utf8"),
      env: { ...process.env },
      pathToClaudeCodeExecutable: process.env.FIXBOT_CLI,
    },
  })) {
    stream.push(msg);
    if (msg.type === "system" && msg.subtype === "init" && tInit === null) tInit = performance.now() - t0;
    if (msg.type === "assistant" && tFirst === null) tFirst = performance.now() - t0;
  }
} catch (e) {
  error = String(e).slice(0, 500);  // e.g. thrown after an error_max_turns result
}
writeFileSync(`${outPrefix}.stream.jsonl`, stream.map((m) => JSON.stringify(m)).join("\n") + "\n");
writeFileSync(`${outPrefix}.timing.json`, JSON.stringify({
  t_init_s: tInit && tInit / 1000, t_first_assistant_s: tFirst && tFirst / 1000,
  wall_s: (performance.now() - t0) / 1000, error }));
