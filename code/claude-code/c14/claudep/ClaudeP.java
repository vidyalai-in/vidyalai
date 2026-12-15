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
