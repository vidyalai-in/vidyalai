"""tracker: an MCP server that serves a project's issue reports from a folder of Markdown files."""
import re, sys
from pathlib import Path
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

ISSUES = Path(sys.argv[1])  # one <ID>.md file per issue; its first line is the title
mcp = MCPServer("tracker", instructions="The project's issue tracker: bug reports by ID, e.g. ISS-101.")

@mcp.tool(structured_output=False)
def list_issues() -> str:
    """List open issues, one 'ID: title' per line."""
    return "\n".join(f"{p.stem}: {p.read_text().splitlines()[0]}" for p in sorted(ISSUES.glob("*.md")))

@mcp.tool(structured_output=False)
def get_issue(issue_id: str) -> str:
    """Return the full text of one issue by its ID, for example ISS-101."""
    if not re.fullmatch(r"ISS-\d+", issue_id) or not (ISSUES / f"{issue_id}.md").is_file():
        raise ToolError(f"No issue {issue_id}")  # the ID check also blocks paths like ../../x
    return (ISSUES / f"{issue_id}.md").read_text()

@mcp.resource("issue://{issue_id}")
def issue(issue_id: str) -> str:
    """One issue as Markdown."""
    return get_issue(issue_id)

@mcp.prompt()
def fix_issue(issue_id: str) -> str:
    """Fix one tracker issue."""
    return f"Read issue {issue_id} with get_issue, fix it in the library's source, and run the tests for the module you changed."

if __name__ == "__main__":
    mcp.run()
