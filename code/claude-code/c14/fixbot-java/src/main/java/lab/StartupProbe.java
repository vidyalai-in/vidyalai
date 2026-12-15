package lab;

import java.lang.management.ManagementFactory;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;

import in.vidyalai.claude.sdk.ClaudeAgentOptions;
import in.vidyalai.claude.sdk.ClaudeSDK;

/** Start-up probe (no prompt, no model call): fixbot's options, connect(), close(). Prints timings as JSON. */
public final class StartupProbe {
    public static void main(String[] a) throws Exception {
        long t0 = System.nanoTime();
        double jvmToMain = (System.currentTimeMillis() - ManagementFactory.getRuntimeMXBean().getStartTime()) / 1000.0;
        Path wd = Path.of(a[0]);
        ClaudeAgentOptions opts = Fixbot.options(wd, System.getenv(), wd.getParent().resolve("probe.audit.jsonl"),
                new ArrayList<>(), "claude-haiku-5-5", Files.readString(Path.of(a[1])), Path.of(a[2]));
        double tOpts = Fixbot.secs(t0);
        var client = ClaudeSDK.createClient(opts);
        client.connect();
        double tConnect = Fixbot.secs(t0);
        client.close();
        double tClose = Fixbot.secs(t0);
        System.out.printf("{\"jvm_start_to_main_s\": %.4f, \"options_s\": %.4f, \"connect_s\": %.4f, \"close_s\": %.4f}%n",
                jvmToMain, tOpts, tConnect, tClose);
        System.exit(0);
    }
}
