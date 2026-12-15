package lab;

import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

import in.vidyalai.claude.sdk.mcp.SdkMcpTool;
import in.vidyalai.claude.sdk.mcp.ToolResult;

/** Isolation probe for the Java run_tests tool (same probe as Part 13): java lab.ProbeRunTests WORKDIR */
public final class ProbeRunTests {
    @SuppressWarnings("unchecked")
    public static void main(String[] a) throws Exception {
        Path wd = Path.of(a[0]);
        var tool = (SdkMcpTool<Map<String, Object>>) Fixbot.runTests(wd, System.getenv(), new ArrayList<>());
        for (List<String> paths : List.of(List.of("test_probe.py"), List.of("tests/*.py"), List.of("../../../etc/passwd"))) {
            ToolResult r = tool.invoke(Map.of("paths", paths)).get();
            System.out.println("=== " + paths + " isError=" + r.isError());
            System.out.println(r.content());
        }
    }
}
