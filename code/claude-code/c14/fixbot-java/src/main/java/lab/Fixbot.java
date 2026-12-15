package lab;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;
import java.util.regex.Pattern;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.SerializationFeature;

import in.vidyalai.claude.sdk.ClaudeAgentOptions;
import in.vidyalai.claude.sdk.ClaudeSDK;
import in.vidyalai.claude.sdk.mcp.SdkMcpServer;
import in.vidyalai.claude.sdk.mcp.SdkMcpTool;
import in.vidyalai.claude.sdk.mcp.ToolResult;
import in.vidyalai.claude.sdk.types.permission.PermissionMode;
import in.vidyalai.claude.sdk.types.config.SettingSource;
import in.vidyalai.claude.sdk.types.config.SystemPromptPreset;
import in.vidyalai.claude.sdk.types.hook.HookEvent;
import in.vidyalai.claude.sdk.types.hook.HookMatcher;
import in.vidyalai.claude.sdk.types.hook.input.PreToolUseHookInput;
import in.vidyalai.claude.sdk.types.hook.output.HookOutput;
import in.vidyalai.claude.sdk.types.hook.output.PreToolUseHookSpecificOutput;
import in.vidyalai.claude.sdk.types.message.AssistantMessage;
import in.vidyalai.claude.sdk.types.message.Message;
import in.vidyalai.claude.sdk.types.message.ResultMessage;
import in.vidyalai.claude.sdk.types.message.SystemMessage;
import in.vidyalai.claude.sdk.types.permission.PermissionDecision;
import in.vidyalai.claude.sdk.types.permission.PermissionResultAllow;

/**
 * fixbot: Part 13's repository-maintenance agent, ported to the Java Agent SDK (in.vidyalai 0.2.9).
 *
 * Given a work dir (a git checkout) and an issue prompt, fixbot fixes the issue in the source and returns
 * a structured report. Same pieces as the Python original (c13/agent/fixbot.py, frozen in SPEC.md):
 * Claude Code's preset system prompt plus append_prompt.md; one in-process MCP tool, run_tests (server
 * "lab"), which runs pytest on 1-5 named test files under bubblewrap with no network and /home hidden
 * (an in-process tool runs in THIS JVM, outside Claude Code's sandbox, so it sandboxes the model-written
 * code it executes itself); a PreToolUse hook that denies pip install, curl, wget and git push in Bash and
 * logs every tool call to an audit JSONL file; a canUseTool callback that allows the calls that reach it
 * and records them; structured output (schema.json).
 *
 * Authentication: the SDK runs the Claude Code CLI, which uses whatever login the CLI has (claude, then
 * /login) or ANTHROPIC_API_KEY. Products you build for other people must use API keys.
 */
public final class Fixbot {

    static final Path SPEC = Path.of(System.getProperty("fixbot.spec",
            System.getProperty("user.home") + "/.cache/vidyalai-scratch/c13/agent"));
    static final ObjectMapper JSON = new ObjectMapper().disable(SerializationFeature.FAIL_ON_EMPTY_BEANS);
    static final String APPEND = read(SPEC.resolve("append_prompt.md"));
    static final Map<String, Object> SCHEMA = readJson(SPEC.resolve("schema.json"));
    static final Pattern DENY = Pattern.compile("\\bpip3?\\s+install\\b|\\bcurl\\b|\\bwget\\b|\\bgit\\s+push\\b");
    static final String DENY_REASON = "fixbot policy: no package installs, downloads or pushes (there is no network). "
            + "Work with what is installed.";
    static final String RUN_TESTS_DESC = "Run pytest on 1 to 5 named test files or pytest node ids, given relative to "
            + "the repository root (for example tests/test_x.py or tests/test_x.py::TestY::test_z). No globs and no "
            + "directories. Runs offline with a 300-second limit; returns the exit code and the last 60 lines of output.";
    static final Map<String, Object> RUN_TESTS_SCHEMA = Map.of("type", "object", "required", List.of("paths"),
            "properties", Map.of("paths", Map.of("type", "array", "items", Map.of("type", "string"),
                    "minItems", 1, "maxItems", 5)));

    /** Everything one run produced: the result, the init data, timings and the raw message stream. */
    public record Outcome(ResultMessage result, Map<String, Object> init, List<Map<String, Object>> stream,
            List<Map<String, Object>> testCalls, Double tConnectS, Double tInitS, Double tFirstAssistantS,
            double wallS) {
    }

    /** An error message, or null if every path is a test file (or node id) inside wd. */
    static String checkPaths(Path wd, Object paths) {
        if (!(paths instanceof List<?> list) || list.isEmpty() || list.size() > 5) {
            return "paths must be a list of 1 to 5 test files or node ids";
        }
        for (Object o : list) {
            if (!(o instanceof String p) || p.isEmpty() || p.matches(".*[*?\\[\\]].*")) {
                return "not allowed (no globs): '" + o + "'";
            }
            Path f = wd.resolve(p.split("::")[0]);
            if (!Files.isRegularFile(f) || !realPath(f).startsWith(realPath(wd))) {
                return "not a test file inside the repository: '" + p + "'";
            }
        }
        return null;
    }

    /** pytest inside bubblewrap: no network, /home and /tmp hidden, only the work dir writable. */
    static List<String> bwrapCmd(Path wd, Map<String, String> env, List<String> paths) {
        String venv = env.get("VIRTUAL_ENV");
        List<String> cmd = new ArrayList<>(List.of("bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc",
                "--tmpfs", "/home", "--tmpfs", "/tmp", "--ro-bind", venv, venv, "--bind", wd.toString(), wd.toString(),
                "--unshare-net", "--unshare-pid", "--die-with-parent", "--new-session", "--clearenv",
                "--chdir", wd.toString()));
        for (String k : List.of("PATH", "VIRTUAL_ENV", "PYTHONPATH")) {
            cmd.addAll(List.of("--setenv", k, env.get(k)));
        }
        cmd.addAll(List.of("--setenv", "HOME", wd.toString(), "--setenv", "LANG", "C.UTF-8"));
        cmd.addAll(List.of("--", venv + "/bin/python", "-m", "pytest", "-q", "-p", "no:cacheprovider"));
        cmd.addAll(paths);
        return cmd;
    }

    static SdkMcpTool<?> runTests(Path wd, Map<String, String> env, List<Map<String, Object>> calls) {
        return SdkMcpTool.create("run_tests", RUN_TESTS_DESC, RUN_TESTS_SCHEMA, args -> {
            Object paths = args.get("paths");
            String err = checkPaths(wd, paths);
            if (err != null) {
                calls.add(entry("paths", paths, "error", err));
                return CompletableFuture.completedFuture(ToolResult.error(err));
            }
            @SuppressWarnings("unchecked")
            List<String> ps = (List<String>) paths;
            try {
                Path out = Files.createTempFile("run_tests", ".log");
                Process p = new ProcessBuilder(bwrapCmd(wd, env, ps)).redirectErrorStream(true)
                        .redirectOutput(out.toFile()).start();
                if (!p.waitFor(300, TimeUnit.SECONDS)) {
                    p.destroyForcibly().waitFor();
                    calls.add(entry("paths", ps, "exit", "timeout"));
                    return CompletableFuture.completedFuture(ToolResult.error("timed out after 300 s"));
                }
                List<String> lines = Files.readAllLines(out);
                Files.delete(out);
                String tail = String.join("\n", lines.subList(Math.max(0, lines.size() - 60), lines.size()));
                calls.add(entry("paths", ps, "exit", p.exitValue()));
                return CompletableFuture.completedFuture(ToolResult.text("exit code " + p.exitValue() + "\n" + tail));
            } catch (IOException | InterruptedException e) {
                calls.add(entry("paths", ps, "error", e.toString()));
                return CompletableFuture.completedFuture(ToolResult.error(e.toString()));
            }
        });
    }

    static synchronized void log(Path audit, Map<String, Object> rec) {
        Map<String, Object> row = new LinkedHashMap<>();
        row.put("ts", Instant.now().toEpochMilli() / 1000.0);
        row.putAll(rec);
        try {
            Files.writeString(audit, JSON.writeValueAsString(row) + "\n", java.nio.file.StandardOpenOption.CREATE,
                    java.nio.file.StandardOpenOption.APPEND);
        } catch (IOException e) {
            throw new java.io.UncheckedIOException(e);
        }
    }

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

    static ClaudeAgentOptions.CanUseTool canUseTool(Path audit) {
        return (name, args, context) -> {
            log(audit, entry("event", "can_use_tool", "tool", name, "input", args, "decision", "allow"));
            return CompletableFuture.completedFuture(new PermissionResultAllow(args));
        };
    }

    static ClaudeAgentOptions options(Path wd, Map<String, String> env, Path audit, List<Map<String, Object>> testCalls,
            String model, String settings, Path cliPath) {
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
    }

    /** Run fixbot once. */
    public static Outcome fix(Path wd, String prompt, Map<String, String> env, Path audit, String model,
            String settings, Path cliPath) {
        List<Map<String, Object>> testCalls = Collections.synchronizedList(new ArrayList<>());
        List<Map<String, Object>> stream = new ArrayList<>();
        ClaudeAgentOptions opts = options(wd, env, audit, testCalls, model, settings, cliPath);
        long t0 = System.nanoTime();
        Double tConnect = null, tInit = null, tFirst = null;
        Map<String, Object> init = Map.of();
        ResultMessage result = null;
        try (var client = ClaudeSDK.createClient(opts)) {
            client.connect();
            tConnect = secs(t0);
            client.sendMessage(prompt);
            for (Message msg : client.receiveResponse()) {
                stream.add(toJson(msg));
                if (msg instanceof SystemMessage s && "init".equals(s.subtype()) && tInit == null) {
                    tInit = secs(t0);
                    init = s.data();
                } else if (msg instanceof AssistantMessage && tFirst == null) {
                    tFirst = secs(t0);
                } else if (msg instanceof ResultMessage r) {
                    result = r;
                }
            }
        }
        return new Outcome(result, init, stream, testCalls, tConnect, tInit, tFirst, secs(t0));
    }

    static Path realPath(Path p) {
        try {
            return p.toRealPath();
        } catch (IOException e) {
            return p.toAbsolutePath().normalize();
        }
    }

    static double secs(long t0) {
        return (System.nanoTime() - t0) / 1e9;
    }

    @SuppressWarnings("unchecked")
    static Map<String, Object> toJson(Message msg) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("_type", msg.getClass().getSimpleName());
        m.putAll(JSON.convertValue(msg, Map.class));
        return m;
    }

    static Map<String, Object> entry(Object... kv) {
        Map<String, Object> m = new LinkedHashMap<>();
        for (int i = 0; i < kv.length; i += 2) {
            m.put((String) kv[i], kv[i + 1]);
        }
        return m;
    }

    static String read(Path p) {
        try {
            return Files.readString(p);
        } catch (IOException e) {
            throw new java.io.UncheckedIOException(e);
        }
    }

    @SuppressWarnings("unchecked")
    static Map<String, Object> readJson(Path p) {
        try {
            return JSON.readValue(p.toFile(), HashMap.class);
        } catch (IOException e) {
            throw new java.io.UncheckedIOException(e);
        }
    }

    /** java lab.Fixbot WORKDIR ISSUE_FILE: one run with the process environment, printing the report. */
    public static void main(String[] args) throws IOException {
        Path wd = Path.of(args[0]).toAbsolutePath();
        Outcome out = fix(wd, Files.readString(Path.of(args[1])), System.getenv(),
                wd.getParent().resolve(wd.getFileName() + ".audit.jsonl"), "claude-haiku-5-5", null,
                java.util.Arrays.stream(System.getenv("PATH").split(":")).map(d -> Path.of(d, "claude"))
                        .filter(Files::isExecutable).findFirst().orElseThrow());
        System.out.println(JSON.writerWithDefaultPrettyPrinter().writeValueAsString(out.result().structuredOutput()));
        System.out.println(out.result().numTurns() + " " + out.result().totalCostUsd());
    }
}
