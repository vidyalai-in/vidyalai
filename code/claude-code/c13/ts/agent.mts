// The fixbot core in TypeScript: node agent.mts "<issue text>" (tested on Node 24; needs bwrap, and pytest for python3)
import { query, tool, createSdkMcpServer } from "@anthropic-ai/claude-agent-sdk";
import { z } from "zod";
import { execFileSync } from "node:child_process";

const wd = process.cwd();
const runTests = tool("run_tests", "Run pytest on 1 to 5 named test files. Offline, 300 s limit.",
  { paths: z.array(z.string()).min(1).max(5) },
  async ({ paths }) => {
    const args = ["--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/home",
      "--bind", wd, wd, "--unshare-net", "--die-with-parent", "--chdir", wd, "--", "python3", "-m", "pytest", "-q", ...paths];
    let out: string, code = 0;
    try { out = execFileSync("bwrap", args, { encoding: "utf8", timeout: 300_000 }); }
    catch (e: any) { out = String(e.stdout ?? e); code = e.status ?? 1; }
    return { content: [{ type: "text", text: `exit code ${code}\n${out.split("\n").slice(-60).join("\n")}` }] };
  });

for await (const msg of query({
  prompt: process.argv[2],
  options: {
    model: "claude-haiku-5-5", permissionMode: "acceptEdits", maxTurns: 40, persistSession: false,
    systemPrompt: { type: "preset", preset: "claude_code", append: "Run tests only with the run_tests tool." },
    settingSources: ["project"], strictMcpConfig: true,
    mcpServers: { lab: createSdkMcpServer({ name: "lab", tools: [runTests] }) },
    hooks: { PreToolUse: [{ hooks: [async (input: any) =>
      /\bpip3?\s+install\b|\bcurl\b|\bwget\b|\bgit\s+push\b/.test(input.tool_input?.command ?? "")
        ? { hookSpecificOutput: { hookEventName: "PreToolUse", permissionDecision: "deny",
            permissionDecisionReason: "No installs, downloads or pushes here." } } : {}] }] },
    canUseTool: async (name, input) => ({ behavior: "allow", updatedInput: input }),
    env: { ...process.env },  // TypeScript replaces the child's environment; Python merges
  },
})) if (msg.type === "result") console.log(msg.subtype, msg.num_turns, msg.total_cost_usd);
