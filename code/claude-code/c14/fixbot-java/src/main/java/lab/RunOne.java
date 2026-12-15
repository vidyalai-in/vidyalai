package lab;

import java.lang.management.ManagementFactory;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;

/**
 * Lab harness for one measured fixbot run (not part of the agent): runs Fixbot.fix() with this process's
 * environment (the Python driver starts the JVM with cc_run.clean_env() + hard_tasks.dev_env()), watches
 * which CLAUDE and ANTHROPIC variable names reach the CLI child, and writes out.json and stream.jsonl.
 *
 * java lab.RunOne WORKDIR PROMPT_FILE SETTINGS_FILE OUT_DIR MODEL CLI_PATH
 */
public final class RunOne {
    public static void main(String[] a) throws Exception {
        long mainNanos = System.nanoTime();
        long jvmStartMs = ManagementFactory.getRuntimeMXBean().getStartTime();
        long mainMs = System.currentTimeMillis();
        Map<String, String> env = System.getenv();
        for (String k : env.keySet()) {
            if (k.startsWith("ANTHROPIC") || (k.startsWith("CLAUDE") && !Set.of("CLAUDE_CONFIG_DIR",
                    "CLAUDE_SECURESTORAGE_CONFIG_DIR", "CLAUDE_CODE_DISABLE_AUTO_MEMORY").contains(k))) {
                throw new IllegalStateException("unexpected variable in the JVM environment: " + k);
            }
        }
        Path wd = Path.of(a[0]).toAbsolutePath();
        Path outDir = Path.of(a[3]);
        Files.createDirectories(outDir);
        Set<String> childKeys = new TreeSet<>();
        Thread watcher = Thread.startVirtualThread(() -> {
            for (int i = 0; i < 120 && childKeys.isEmpty(); i++) {
                try {
                    Thread.sleep(500);
                } catch (InterruptedException e) {
                    return;
                }
                ProcessHandle.current().children().forEach(ph -> {
                    try {
                        for (String e : Files.readString(Path.of("/proc/" + ph.pid() + "/environ")).split("\0")) {
                            String k = e.split("=", 2)[0];
                            if (k.startsWith("CLAUDE") || k.startsWith("ANTHROPIC")) {
                                synchronized (childKeys) {
                                    childKeys.add(k);
                                }
                            }
                        }
                    } catch (Exception ignored) {
                    }
                });
            }
        });
        Path audit = wd.getParent().resolve(wd.getFileName() + ".audit.jsonl");
        // 1200 s per run, as cc_run.run and Part 13: exit (the SDK's shutdown hook stops the CLI child).
        Thread.startVirtualThread(() -> {
            try {
                Thread.sleep(1_200_000);
                Files.writeString(outDir.resolve("out.json"), "{\"timed_out\": true, \"audit\": \"" + audit + "\"}");
            } catch (Exception e) {
                return;
            }
            System.exit(3);
        });
        String settings = Files.readString(Path.of(a[2]));
        Map<String, Object> row = new LinkedHashMap<>();
        row.put("jvm_start_to_main_s", (mainMs - jvmStartMs) / 1000.0);
        row.put("jvm_start_epoch", jvmStartMs / 1000.0);
        row.put("main_epoch", mainMs / 1000.0);
        try {
            row.put("fix_start_epoch", System.currentTimeMillis() / 1000.0);
            Fixbot.Outcome out = Fixbot.fix(wd, Files.readString(Path.of(a[1])), env, audit, a[4], settings, Path.of(a[5]));
            row.put("fix_end_epoch", System.currentTimeMillis() / 1000.0);
            row.put("main_to_fix_s", (System.nanoTime() - mainNanos) / 1e9 - out.wallS());
            row.put("result", out.result() == null ? null : Fixbot.JSON.convertValue(out.result(), Map.class));
            row.put("init", out.init());
            row.put("test_calls", out.testCalls());
            row.put("t_connect_s", out.tConnectS());
            row.put("t_init_s", out.tInitS());
            row.put("t_first_assistant_s", out.tFirstAssistantS());
            row.put("sdk_wall_s", out.wallS());
            StringBuilder sb = new StringBuilder();
            for (Map<String, Object> m : out.stream()) {
                sb.append(Fixbot.JSON.writeValueAsString(m)).append('\n');
            }
            Files.writeString(outDir.resolve("stream.jsonl"), sb.toString());
        } catch (Exception e) {
            row.put("sdk_error", e.getClass().getName() + ": " + e.getMessage());
            e.printStackTrace();
        }
        watcher.interrupt();
        synchronized (childKeys) {
            row.put("child_env_keys", childKeys);
        }
        row.put("audit", audit.toString());
        row.put("exit_epoch", System.currentTimeMillis() / 1000.0);
        Files.writeString(outDir.resolve("out.json"), Fixbot.JSON.writerWithDefaultPrettyPrinter().writeValueAsString(row));
        System.exit(0);
    }
}
