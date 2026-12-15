---
title: "The Agent SDK in Java: Claude Code on the JVM"
description: "How an unofficial Java SDK drives Claude Code over the CLI's stdin control protocol, and Part 13's agent ported to it: results, timings and code size."
slug: "claude-agent-sdk-java"
category: "coding-agents"
tags: ["claude-code", "agents", "tool-use", "architecture", "latency"]
series: "claude-code"
seriesOrder: 14
pubDate: 2026-12-27
---

## TL;DR

Anthropic ships the Claude Agent SDK for Python and TypeScript only. This part covers `in.vidyalai:claude-agent-sdk-java`, a Java port that is unofficial: Anthropic did not make it and does not support it, and it is maintained by VidyalAI, the publisher of this site. A third-party SDK can exist because the official ones are thin clients. They start the `claude` CLI and exchange JSON lines with it over stdin and stdout, and hooks, permission checks and tools that run inside your own process all travel the same way. Part 13's repository-fixing agent, ported line for line to Java SDK 0.2.9 and run twice on the same 12 hard tasks with Claude Haiku 5.5, resolved 15 of 24 runs (95% CI 43 to 79%) against 14 of 24 for the Python original (39 to 76%). That is no clear difference: one model, Python repositories only, and 24 runs per arm. Median cost per run was $0.031 in both, the first reply came a median 2.9 and 3.0 seconds after start, and starting and stopping the JVM took about 0.15 seconds per run outside the agent call. The Java agent is 235 lines of code against 126 for Python.

## Why it matters

Anthropic's docs answer the Java developer in one sentence: to drive the same agent loop "from a language other than Python or TypeScript, run the CLI as a subprocess with the `-p` flag and `--output-format json`" ([Agent SDK overview](https://code.claude.com/docs/en/agent-sdk/overview)). That gives you one answer at the end of the run. It gives you no hook that runs your code before each tool call, no callback that approves or refuses a call, and no tool implemented inside your own service.

The official SDKs get all three from the same CLI, through a protocol on stdin and stdout that the CLI reference only half describes. Ported to an unofficial Java SDK that speaks that protocol, Part 13's agent resolved 15 of 24 hard-task runs against 14 of 24 for Anthropic's Python SDK, at the same median list-price estimate of $0.031 a run. An agent inside a JVM service needs that two-way channel whenever it has to call back into the service.

## The intuition

Think of the `claude` CLI as an engine with a diagnostic socket. Anthropic builds two dashboards that plug into it, one for Python and one for TypeScript. The engine does all the work: the model calls, the tools, the sandbox. The dashboard shows what happens and lets you press a few buttons, such as "refuse this command". A third-party SDK is an aftermarket dashboard on the same plug, wired up by someone else.

The analogy breaks at the socket. A car's diagnostic port follows a published standard. This socket's protocol has no published specification. Its reference is the CLI's behavior and the official SDKs' source code, and both change every few days: the Python SDK shipped four releases between 4 and 11 December 2026 ([PyPI](https://pypi.org/project/claude-agent-sdk/)). An aftermarket dashboard has to follow those changes one commit at a time. When it falls behind, the plug still fits, but some buttons stop working.

## How a third-party SDK can exist: the control protocol

Part 13 showed that the Agent SDK is Claude Code's agent loop as a library. The [hosting page](https://code.claude.com/docs/en/agent-sdk/hosting) puts it plainly: "When your code calls `query()`, the SDK spawns a separate `claude` CLI process and talks to it over stdio." Nothing in that design is specific to Python. Any language that can start a process and read and write lines of JSON can do it.

To see exactly what flows, the lab put a small recording script in front of the real binary for one run of the Java agent and saved both directions. The SDK started the CLI with these flags, among others:

| Flag the SDK passed | What it does |
|---|---|
| `--input-format stream-json`, `--output-format stream-json --verbose` | one JSON object per line in both directions |
| `--permission-prompt-tool=stdio` | permission questions come back over stdout instead of going to a terminal; the [CLI reference](https://code.claude.com/docs/en/cli-reference) documents this flag only with an MCP tool name, not the value `stdio` |
| `--mcp-config {"mcpServers": {"lab": {"type": "sdk", "name": "lab"}}}` | an MCP server of type `sdk`: the CLI forwards its JSON-RPC requests to the host process |
| `--json-schema=...`, `--max-turns=40`, `--setting-sources=project`, `--strict-mcp-config` | the options you set, turned into ordinary flags |

The child process's environment also carried three variables the SDK adds: `CLAUDE_CODE_ENTRYPOINT=sdk-java`, `CLAUDE_AGENT_SDK_VERSION` and `CLAUDE_CODE_SDK_READS_SESSION_STATE=1`.

Then the two processes talk, one JSON object per line. The SDK opens with a `control_request` of subtype `initialize`, which lists the hook callbacks it has registered, then sends the user's prompt. From there the CLI runs the agent loop and, whenever it needs the host, sends a `control_request` and waits for the matching `control_response`. In the recorded run, a 15-turn fix of a toolz bug, the CLI sent 13 `hook_callback` requests (one per tool call, since the hook matched every tool), 2 `can_use_tool` requests and 5 `mcp_message` requests, and the SDK answered all 20. Between them came the usual stream-json transcript: 24 assistant messages, 14 user messages with tool results, an `init` message and one `result`.

A permission check looks like this on the wire (shortened):

```json
{"type": "control_request", "request_id": "1090a6b6-...", "request": {"subtype": "can_use_tool",
 "tool_name": "mcp__lab__run_tests", "input": {"paths": ["toolz/tests/test_dicttoolz.py"]}, ...}}
{"type": "control_response", "response": {"subtype": "success", "request_id": "1090a6b6-...",
 "response": {"behavior": "allow", "updatedInput": {"paths": ["toolz/tests/test_dicttoolz.py"]}}}}
```

In-process tools use the same channel. The CLI treats the host as an MCP server: it sends `initialize`, `tools/list` and then `tools/call` as JSON-RPC wrapped in `mcp_message` requests, and the SDK answers with the tool's result. The tool's code never leaves your process.

![Sequence diagram of one Java SDK session: the JVM spawns the claude CLI with stream-json input and the stdio permission tool, sends an initialize control request with its hook callback ids and then the user message; the CLI calls the Claude API, gets a Bash tool call back, asks the JVM through a hook_callback control request and gets an empty response or a deny; later it asks can_use_tool for run_tests and gets allow, sends mcp_message tools/call and gets the pytest output, and streams assistant, user and result messages back to the JVM.](/diagrams/c14-control-protocol.svg "One fixbot session as seen on the CLI's stdin and stdout.")

None of the `control_request` subtypes appears on the documentation pages fetched for this article (the CLI reference, headless mode and the Agent SDK pages, as of Claude Code 2.1.346). The flags are documented. The conversation over them is defined by the CLI and the official SDKs' source. That is why a port is possible, and also why it needs care: the Java SDK's changelog for 0.2.9 names the Python SDK commit it was synced to.

## Java design: sealed types, virtual threads and callbacks

The Java SDK copies the Python SDK's structure and uses Java's own tools where Python uses `async`. The claims below were checked against the 0.2.9 source jar from Maven Central as well as the README.

Messages are a sealed hierarchy of records. A record is a Java class that only holds data, fixed when it is built. A sealed interface lists every class allowed to implement it, so the compiler knows the full set. `Message` permits 13 types (`UserMessage`, `AssistantMessage`, `SystemMessage`, `ResultMessage`, four task messages, `StreamEvent`, `RateLimitEvent` and three more), and a `switch` over them without a `default` branch stops compiling when a new version adds a type. Each record field carries its wire name, such as `@JsonProperty("total_cost_usd")`, so Jackson, the JSON library the SDK uses, maps the CLI's lines straight onto records. A content block the SDK doesn't recognize becomes an `UnknownBlock` instead of an error.

Calls block and run on virtual threads. Where Python writes `async for`, Java uses a plain `Iterator<Message>` that waits until the next message arrives. A virtual thread is a lightweight thread scheduled by the JVM rather than the operating system (Java 21 and later), so a blocked one costs almost nothing. The SDK compiles for Java 17 and looks up `Thread.ofVirtual()` at run time: on 21 or later its reader and callback threads are virtual, on 17 to 20 they are ordinary daemon threads. Each incoming control request gets its own thread on purpose. A tool call holds its thread until the tool returns, and the CLI's "cancel that call" arrives as a separate request; with a fixed pool, the cancel could queue behind the very call it is meant to stop.

Callbacks return a `CompletableFuture`, Java's handle for a result that may arrive later, so a hook, permission callback or tool can answer at once or after slow work. This is fixbot's PreToolUse hook, unchanged from the lab code:

```java
static HookMatcher.HookCallback preToolUse(Path audit) {
    return (input, context) -> {
        if (input instanceof PreToolUseHookInput in) {
            Map<String, Object> args = in.toolInput() == null ? Map.of() : in.toolInput();
            Object command = args.get("command");
            if ("Bash".equals(in.toolName()) && command != null && DENY.matcher(command.toString()).find()) {
                log(audit, entry("event", "PreToolUse", "tool", in.toolName(), "input", args, "decision", "deny"));
                return CompletableFuture.completedFuture(HookOutput.builder().hookSpecificOutput(
                        new PreToolUseHookSpecificOutput(PermissionDecision.DENY, DENY_REASON, null, null)).build());
            }
            log(audit, entry("event", "PreToolUse", "tool", in.toolName(), "input", args, "decision", "pass"));
        }
        return CompletableFuture.completedFuture(HookOutput.empty());
    };
}
```

Tools come from annotated methods or from a schema. `@Tool` on a method, with `@ToolParam` on its parameters, turns a Java signature into a JSON Schema: `List<String>` becomes an array of strings, an enum a list of allowed values, `Optional` an optional parameter. Compile with `-parameters` so the schema can use the real parameter names. For an exact schema, `SdkMcpTool.create(name, description, schemaMap, handler)` takes one as a map; fixbot uses this to keep Part 13's `minItems: 1, maxItems: 5`. Either way the SDK checks the model's arguments against the schema before your handler runs, and a tool whose own schema is invalid can't be called at all.

The rest of the surface follows Python under Java names. `ClaudeAgentOptions` is an immutable builder (`settingSources`, `strictMcpConfig`, `outputFormat`, `maxTurns`). `HookMatcher` takes a failure policy, `HookOnFailure.BLOCK`, so a hook that throws blocks the call instead of letting it through. A `SessionStore` interface mirrors session transcripts to your own storage, such as S3 or a database, so another host can resume them. And a run that stops at `maxTurns` reaches the collecting `ClaudeSDK.query()` as a `QueryFailedException` that still carries the messages and the final result.

## Parity with the Python SDK

The repository's [parity document](https://github.com/vidyalai-in/claude-agent-sdk-java/blob/main/docs/PYTHON_SDK_PARITY.md) says 0.2.9 is synced with Python SDK 0.2.192 plus three later pull requests (#1620, #1626 and #1635). A GitHub comparison shows those three are the only feature commits on the Python SDK's main branch after 0.2.192, as of 14 December 2026; PyPI's newest Python release is 0.2.193, from 11 December. The document claims "100%" parity and lists deliberate differences. These are the ones that matter when you choose:

| Area | Python SDK 0.2.193 | Java SDK 0.2.9 |
|---|---|---|
| The CLI | bundled in the wheel (its `_bundled` folder is 292 MB on Linux) | installed separately; found on `PATH` or in a few standard folders, or set with `cliPath` |
| What you download | one wheel with the binary inside | a 577 KB jar plus Jackson, JSpecify and a schema validator: 3.6 MB of jars |
| One-shot `query()` | an async iterator, messages as they arrive | collects a `List<Message>`; stream with `ClaudeSDKClient` |
| Concurrency | `async`/`await` on asyncio or trio | blocking iterators on virtual threads |
| `user` (run the CLI as another OS user) | supported | refused at `connect()`, since `ProcessBuilder` can't switch users |
| `--await-initialize` | added for the bundled CLI | not added; pass it in `extraArgs` |
| Hook input | a dict with every field the CLI sends | typed records; fields newer than the record (here `model`, `context_window`, `scratchpad_dir`) only through `raw()` |
| Source size, non-blank non-comment lines | 8,217 | 17,092 |

Two TypeScript-only options, `alwaysLoad` for SDK tools and `permissionPrompts: 'none'`, are in neither.

## Porting fixbot

Part 13 froze fixbot's specification so the two versions could be compared: the same appended system prompt, `run_tests` tool and description, hook pattern, permission callback, schema and flags. The Java version is one file, and its options builder reads almost like the Python keyword arguments:

```java
return ClaudeAgentOptions.builder()
        .model(model).permissionMode(PermissionMode.ACCEPT_EDITS).maxTurns(40).cwd(wd)
        .systemPrompt(SystemPromptPreset.claudeCode(APPEND))
        .settingSources(List.of(SettingSource.PROJECT)).strictMcpConfig(true)
        .mcpServers(Map.of("lab", SdkMcpServer.create("lab", List.of(runTests(wd, env, testCalls))).toConfig()))
        .hooks(Map.of(HookEvent.PRE_TOOL_USE, List.of(new HookMatcher(List.of(preToolUse(audit))))))
        .canUseTool(canUseTool(audit))
        .outputFormat(Map.of("type", "json_schema", "schema", SCHEMA))
        .settings(settings).env(env).cliPath(cliPath)
        .extraArgs(Collections.singletonMap("no-session-persistence", null))
        .build();
```

Three details needed care. First, Java's `ClaudeSDK.query()` returns only when the run is over, so the port uses `ClaudeSDKClient` (`connect()`, `sendMessage()`, then iterate `receiveResponse()`) to time the first message, as Python's streaming `query()` allows. Second, `extraArgs` takes `null` to mean a flag with no value, and `Map.of` can't hold `null`, hence `singletonMap`. Third, Part 13's safety point applies unchanged. `run_tests` executes model-written code in the JVM's own process tree, outside Claude Code's sandbox, so the Java tool also runs pytest under `bwrap` (bubblewrap, a Linux sandboxing tool) with no network and `/home` hidden. The same probe file confirmed it: a socket connect failed with "Network is unreachable" and a listing of the home folder failed, while the same file run without `bwrap` passed all three of its checks.

## Try it

Question: does the same agent behave the same through an unofficial Java SDK as through Anthropic's Python SDK, and what does the JVM cost in start-up time and code?

Setup. Claude Code 2.1.346 on Linux; OpenJDK 25.0.5 running code compiled for Java 21; Java SDK 0.2.9 from Maven Central (jar SHA-1 checked against Central's); Python SDK 0.2.193 for Part 13's runs. Both agents used `claude-haiku-5-5` at default effort, `acceptEdits`, Claude Code's sandbox with no network and no reads under `/home`, Bash allowed by a settings rule (commands still ran in the sandbox), project settings only, strict MCP config, no session persistence, at most 40 turns and 1,200 seconds per run. Each run got a fresh copy of the task repository and the same issue prompt. The runs used the machine owner's subscription login, isolated from their personal setup, so every dollar figure is the CLI's list-price estimate, not a charge. To reproduce, sign in with your own `claude` login or use your own API key.

Tasks. The series' 12 hard tasks: real fixes from Python projects with shorter, user-style reports, graded by hidden tests. The set is hard mainly because the issues are less detailed (Haiku resolved 40 of 41 runs on the first, detailed versions), and the issue style and the tasks were chosen after seeing calibration runs. Five of the 12 had genuine failures in calibration; they are reported separately as the "hard five". Each agent ran every task twice, 24 runs each. The Python runs are Part 13's, made the same day on the same machine, and the two batches ran at the same time. The installed CLI was updated to 2.1.347 late in the day: all 24 Java runs used 2.1.346, and 4 of the 24 Python runs used 2.1.347.

| Measure (24 runs each) | Java SDK 0.2.9 | Python SDK 0.2.193 |
|---|---|---|
| Resolved, all runs | 15/24 (95% CI 43 to 79%) | 14/24 (39 to 76%) |
| Hard five (10 runs) | 2/10 (6 to 51%) | 2/10 (6 to 51%) |
| Other seven (14 runs) | 13/14 (69 to 99%) | 12/14 (60 to 96%) |
| List-price estimate per run, mean | $0.052 ($0.028 to $0.084) | $0.046 ($0.026 to $0.073) |
| List-price estimate per run, median | $0.031 | $0.031 |
| Turns per run, mean | 21.4 (18.3 to 24.9) | 23.1 (20.0 to 26.6) |
| Input / cache read / cache write / output tokens, mean | 39 / 1.21M / 53k / 26k | 41 / 1.01M / 51k / 26k |
| Time in the SDK per run, median | 149 s | 147 s |
| Start to init message, median | 0.9 s | 0.8 s |
| Start to first assistant message, median | 2.9 s | 3.0 s |
| Runs that used `run_tests` (calls) | 22 (41) | 23 (45) |
| Runs that also ran pytest through Bash | 2 | 1 |
| Permission callback calls, all for `run_tests` | 41 | 45 |
| Hook denials | 0 | 0 |
| Structured output returned | 23 | 23 |
| Said "fixed" but failed the hidden tests | 8 of 23 | 10 of 23 |
| Stopped at the 40-turn limit | 1 | 1 |

Intervals in brackets are 95%: Wilson intervals for rates, bootstrap intervals for means.

![Two-panel bar chart. Left: runs resolved with 95% Wilson intervals, Java SDK then Python SDK: all 12 tasks 15 of 24 and 14 of 24, hard five 2 of 10 and 2 of 10, other seven 13 of 14 and 12 of 14. Right: median seconds with min-to-max lines: a connect-only probe from process start to exit took 2.7 s in Java and 2.5 s in Python; in fixbot runs, start to init message 0.9 and 0.8 s, start to first reply 2.9 and 3.0 s, both with maxima near 6 to 9 s.](/diagrams/c14-java-python.svg "Java and Python fixbot on the 12 hard tasks, two runs each, Claude Haiku 5.5.")

The intervals overlap almost completely. Per task, Java resolved more runs on two tasks, Python on one, and nine tied; each of the three differences is one run. Both versions failed `sqlglot-snowflake-show-semantic` and `sqlglot-tsql-extract-dow-doy` in all four runs, and both ran the tomlkit composite to its turn limit once. The agents also failed in the same way. Every run that returned structured output said `"status": "fixed"`, including 8 Java and 10 Python runs that the hidden tests failed, so the agent's own report is no substitute for a grader. The run that hit 40 turns returned no structured output in either SDK. Python's `query()` raised an error for it, while Java's `ClaudeSDKClient` returned the final `ResultMessage` with `isError()` true: each SDK's documented behavior, and something a port has to handle.

The callbacks behaved the same. Haiku loaded `run_tests` with the ToolSearch tool in 22 Java runs, because tool search defers SDK tools by default, and called it 41 times. Each call reached the permission callback, the only tool that did: `acceptEdits` approved the edits and the Bash rule approved shell commands. A Java run made a mean of 21 callbacks (hooks plus permission checks), all answered in-process.

Where the time goes. The JVM was not the slow part. Across the 24 Java runs the median time from starting the `java` process to `main()` was 0.08 seconds, and the time outside the agent itself about 0.15 seconds in total, out of a median run of 2.5 minutes. In 6 Java runs and 8 Python runs the CLI took 5.4 to 7.1 seconds to send its init message instead of under 1.5. Both SDKs show it, so the delay is on the CLI side; its cause wasn't found. A separate probe measured start-up with no model call: each SDK built fixbot's full options, connected (starting the CLI and finishing the `initialize` exchange) and closed, ten times each, alternating, while Part 13's runs shared the machine. Median process start to exit was 2.65 seconds for Java and 2.50 for Python. Java spent 0.67 seconds building the options, mostly loading classes and compiling the tool's schema validator, then 0.71 seconds connecting; Python spent 0.89 seconds importing and 0.54 connecting.

Code size, counted as non-blank lines that are not comments or docstrings: the Java agent file is 235 lines and the Python one 126, or about 200 and 115 without imports. The extra lines are imports, type declarations and builders; the logic is the same.

The repository's own examples. Before the port, three of the SDK's examples ran against 0.2.9: QuickStart (its model constant changed to Haiku 5.5), McpServer and Hooks. All 11 sessions ended in `success`, at $0.037 in total. In two of McpServer's four prompts Haiku answered without calling the in-process tools at all, the deferred-tool effect again. In Hooks, the PreToolUse hook blocked `rm -rf /tmp/test`, and the model reported the block and did not look for another way to delete the folder.

What it shows: on one real workload, a third-party SDK built on the documented flags and the CLI's control protocol reproduced the official SDK's behavior. The same tool calls reached the same callbacks, the same structured output came back, and the resolved rates fell within each other's noise. What it doesn't show: that the two are equally good in general. That would take more tasks, more models and other languages than Python repositories. It also says nothing about the Java SDK's other features, such as session stores, subagents and plugins, which fixbot doesn't use.

## When to use it and when not

Use the Java SDK when the agent belongs inside a JVM service and needs what only the protocol gives: a hook or permission callback that can see your application's state, or a tool that calls your own code without a network hop. In fixbot those were the `run_tests` tool, the audit hook and the callback, about 21 calls per run.

Use `claude -p` from a `ProcessBuilder` when one answer per run is enough: a nightly report, a classification step in a batch job, a review in CI ([Part 11](/blog/claude-code-headless-ci/) measured that use). It is Anthropic's documented route for other languages and needs no extra library. You still get settings-file hooks and stdio MCP servers, just no in-process callbacks. The setup checklist below has a complete example.

Use a Python sidecar, a small Python service your Java code calls, when you need official support or a new SDK feature on the day it ships, and can run a second runtime. You pay with a network hop for every callback and a second deployment.

Don't use an unofficial SDK without pinning it and testing it against each CLI upgrade, because only the CLI's behavior defines the protocol. The 0.2.9 release itself changed every command line it builds to the `--flag=value` form, following Python, which breaks any wrapper script that parses `--flag value` pairs.

## Setup checklist

As of Claude Code 2.1.346 and Java SDK 0.2.9. You need Java 17 or later (21 or later for virtual threads) and the Claude Code CLI installed separately; sign in with `claude`, then `/login`, or export your own `ANTHROPIC_API_KEY`. The lab code for this series is at https://github.com/vidyalai-in/vidyalai/tree/main/code/claude-code.

Maven:

```xml
<dependency>
    <groupId>in.vidyalai</groupId>
    <artifactId>claude-agent-sdk-java</artifactId>
    <version>0.2.9</version>
</dependency>
```

Gradle: `implementation("in.vidyalai:claude-agent-sdk-java:0.2.9")`. Add `-parameters` to the compiler arguments if you use typed `@Tool` parameters.

Then:

- Pass `cliPath` explicitly in production, so whatever `claude` comes first on `PATH` can't change your agent. The CLI on this machine changed from 2.1.346 to 2.1.347 during the test.
- Set `settingSources(List.of(SettingSource.PROJECT))`, or an empty list, and `strictMcpConfig(true)` for agents that run on servers, so a developer's `~/.claude` settings and MCP servers don't leak in.
- Add `extraArgs(Collections.singletonMap("no-session-persistence", null))` unless you want transcripts on disk.
- Turn the sandbox on through `settings` (a JSON string) or `.sandbox(SandboxSettings.builder()...)`; since 0.2.9 the two are merged key by key.
- Treat in-process tools as code that runs with your service's permissions. If a tool runs anything the model wrote, sandbox it yourself; fixbot uses `bwrap --unshare-net --tmpfs /home`.
- Catch `QueryFailedException` around `ClaudeSDK.query()` when you set `maxTurns` or `maxBudgetUsd`. With `ClaudeSDKClient`, check `ResultMessage.isError()`.
- Add an SLF4J binding, or accept a three-line "No SLF4J providers" notice on stderr the first time an SDK MCP server starts; the schema validator brings in the SLF4J API.

The no-SDK route, a complete program. Run it from a repository folder with Jackson on the class path, `java -cp "lib/*" ClaudeP.java`; in the lab it printed `toolz/dicttoolz.py (list-price estimate $0.0007)`:

```java
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;

/** One headless Claude Code run from Java with no SDK: claude -p, JSON out, a schema, read-only tools. */
public class ClaudeP {
    public static void main(String[] args) throws Exception {
        String schema = """
            {"type":"object","properties":{"file":{"type":"string"}},"required":["file"]}""";
        Process p = new ProcessBuilder("claude", "-p", "Which source file defines dissoc?",
                "--model", "claude-haiku-5-5", "--output-format", "json", "--json-schema", schema,
                "--permission-mode", "dontAsk", "--tools", "Read,Grep,Glob", "--max-turns", "8")
                .redirectError(ProcessBuilder.Redirect.INHERIT).start();
        p.getOutputStream().close();
        JsonNode out = new ObjectMapper().readTree(p.getInputStream());
        if (p.waitFor() != 0 || out.path("is_error").asBoolean() || !out.has("structured_output")) {
            throw new IllegalStateException("no answer: " + out.path("subtype").asText());
        }
        System.out.printf("%s (list-price estimate $%.4f)%n",
                out.get("structured_output").get("file").asText(), out.get("total_cost_usd").asDouble());
    }
}
```

## In the real world

Anthropic's docs name two SDK languages, Python and TypeScript, and point everything else at the CLI ([Agent SDK overview](https://code.claude.com/docs/en/agent-sdk/overview)). The [hosting guide](https://code.claude.com/docs/en/agent-sdk/hosting) describes the model every SDK shares: "One agent session maps to one subprocess. Running N concurrent sessions takes N subprocesses." A Java service pays for each agent with a process: every fixbot run here held one `claude` process for a median of about 2.5 minutes.

The pace of change is the main cost of an unofficial port. The Python SDK went from 0.2.190 on 4 December to 0.2.193 on 11 December 2026 ([PyPI](https://pypi.org/project/claude-agent-sdk/)), and the Java SDK has published 35 versions since its first on 29 January 2026, each syncing a batch of Python changes ([changelog](https://github.com/vidyalai-in/claude-agent-sdk-java/blob/main/docs/CHANGELOG.md)). Its 0.2.9 notes add that the bundled-CLI updates Python shipped in that window, 2.1.327 to 2.1.346, don't apply, because the Java SDK uses whichever CLI you installed.

The rules on accounts are the same for every SDK, official or not. The [legal and compliance page](https://code.claude.com/docs/en/legal-and-compliance) says developers "building products or services that interact with Claude's capabilities, including those using the Agent SDK, should use API key authentication through Claude Console or a supported cloud provider", and that Anthropic does not permit them "to route requests through Free, Pro, Max, or Ultra plan credentials on behalf of their users." The SDK overview adds that, "unless previously approved", third-party developers may not "offer claude.ai login or rate limits for their products". This lab ran on the machine owner's own login for their own test runs; anything you build for other people needs API keys.

## Common misconceptions

- **"Anthropic supports the Java SDK."** It doesn't. It is a community port maintained by VidyalAI. Bug reports go to its own repository, and Anthropic's support covers the CLI and the Python and TypeScript SDKs.
- **"Without an official SDK, Java can only parse `claude -p` output."** The CLI's stream-json mode carries hooks, permission checks and in-process MCP tools in both directions. Any language that can run a process and read JSON lines can implement it, and this port passed Part 13's workload.
- **"An in-process tool is covered by Claude Code's sandbox."** The sandbox wraps the CLI's own Bash tool. A tool your SDK host runs executes in your process with your permissions, so it needs a sandbox of its own.
- **"Java is slower to start, so a Java agent is slower."** Outside the agent call the JVM took about 0.15 seconds of runs that lasted a median 2.5 minutes, and the first reply came at a median 2.9 seconds in Java against 3.0 in Python. Model calls and CLI start-up take the time.
- **"Every tool call goes through `canUseTool`."** Only calls that nothing earlier approved. In fixbot all 41 of the Java callback's calls were for `run_tests`; edits and Bash commands were approved by the permission mode and a settings rule before the callback.

## Key takeaways

- The Agent SDKs are thin clients over one subprocess. The CLI runs the loop, and hooks, permission checks and in-process tools travel as `control_request` lines on stdin and stdout.
- That protocol is what lets an unofficial Java SDK exist. A published spec doesn't define it; the CLI and the official SDKs' source do. So pin versions and retest on CLI upgrades.
- Ported line for line, Part 13's agent resolved 15 of 24 runs in Java and 14 of 24 in Python, both at a median $0.031 a run: no difference the intervals can see.
- The JVM cost about 0.15 seconds a run outside the agent call, and the Java agent took about twice the lines of code, 235 against 126.
- For one answer per run, `claude -p` from `ProcessBuilder` is simpler and documented. Reach for an SDK when callbacks or in-process tools have to see your application's state.

## What's next

Part 15 leaves Anthropic's harness: OpenCode, an open-source coding agent with its own client and server, providers, agents and permissions. It runs on free models only, and the part maps it, feature by feature, onto what this series has measured in Claude Code.

## Further reading

- [Agent SDK overview](https://code.claude.com/docs/en/agent-sdk/overview), Claude Code docs
- [Hosting the Agent SDK](https://code.claude.com/docs/en/agent-sdk/hosting), Claude Code docs
- [Configure permissions](https://code.claude.com/docs/en/agent-sdk/permissions) and [Give Claude custom tools](https://code.claude.com/docs/en/agent-sdk/custom-tools), Agent SDK docs
- [CLI reference](https://code.claude.com/docs/en/cli-reference), Claude Code docs
- [Legal and compliance](https://code.claude.com/docs/en/legal-and-compliance), Claude Code docs
- [Claude Code in Action](https://anthropic.skilljar.com/claude-code-in-action), Anthropic Academy (includes the Agent SDK)
- [claude-agent-sdk-python](https://github.com/anthropics/claude-agent-sdk-python), Anthropic on GitHub: the reference the Java port follows
- [claude-agent-sdk-java](https://github.com/vidyalai-in/claude-agent-sdk-java), with its [architecture notes](https://github.com/vidyalai-in/claude-agent-sdk-java/blob/main/docs/architecture.md) and [parity document](https://github.com/vidyalai-in/claude-agent-sdk-java/blob/main/docs/PYTHON_SDK_PARITY.md), VidyalAI (unofficial)
- [JEP 444: Virtual Threads](https://openjdk.org/jeps/444) and [JEP 409: Sealed Classes](https://openjdk.org/jeps/409), OpenJDK
