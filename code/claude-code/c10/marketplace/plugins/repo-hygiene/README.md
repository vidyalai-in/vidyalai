# repo-hygiene

A small plugin built for Part 10 of VidyalAI's "Coding Agents in Practice" series. It bundles the
release-checklist skill from Part 6, the reviewer subagent from Part 7, the Stop hook and the
dangerous-command guard from Part 8, and a one-tool changelog MCP server. The Stop hook runs the test
paths set in the plugin's `test_paths` option (default `tests`). Hooks and the MCP server run on your
machine with your permissions: read them before you enable the plugin.
