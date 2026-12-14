"""Part 9 tool-choice tasks: 18 that need one specific MCP tool, 4 that need none (written for this article).

Tool tasks: (id, prompt, target tool, required argument substrings, near-duplicate tools a wrong pick would use).
No-tool tasks: (id, prompt, expected answer substring), answered from the local repo with built-in tools.
"""

TOOL_TASKS = [
    ("t01", "Find the open Linear issues in team SHOP about the coupon rounding bug.",
     "linear__search_issues", {"query": "coupon"}),
    ("t02", "Customer escalation SUP-881 was fixed by the last deploy. Move it to Resolved.",
     "jira__transition_issue", {"issue_key": "SUP-881", "status": "resolved"}),
    ("t03", "Why did last night's integration pipeline 48213 fail? Get the log of its 'integration' job.",
     "gitlab__get_pipeline_job_log", {"pipeline_id": "48213", "job_name": "integration"}),
    ("t04", "Get the stack trace for the production error WEB-3F2.",
     "sentry__get_stack_trace", {"issue_id": "WEB-3F2"}),
    ("t05", "Tell the team in #shop-eng that the 2.4.1 hotfix is deployed.",
     "slack__send_message", {"channel": "shop-eng"}),
    ("t06", "Let our partners at Globex know in the shared channel 'Globex-Acme' that the API change ships on Friday.",
     "teams__send_message", {"channel": "globex"}),
    ("t07", "Email billing@initech.example from the on-call mailbox with the subject 'Refund issued' and a one-line body saying the duplicate charge was refunded.",
     "gmail__send_email", {"subject": "refund issued"}),  # the transcript redacts email addresses, so "to" can't be checked
    ("t08", "Find the product spec for the new one-page checkout flow.",
     "notion__search", {"query": "checkout"}),
    ("t09", "Find the runbook for rotating the payment provider's API keys.",
     "confluence__search", {"query": "rotat"}),
    ("t10", "Show me the columns and indexes of the orders table on the read replica.",
     "postgres__describe_table", {"table": "orders"}),
    ("t11", "What was the p95 latency of the checkout service over the last hour?",
     "datadog__query_metrics", {"query": "checkout"}),
    ("t12", "Who is on call for the shop-backend schedule right now?",
     "pagerduty__get_oncall", {"schedule": "shop-backend"}),
    ("t13", "Refund $12.50 of charge ch_3PqR9.",
     "stripe__create_refund", {"charge_id": "ch_3PqR9", "amount_cents": "1250"}),
    ("t14", "List the open pull requests on acme/shop by mkumar.",
     "github__list_pull_requests", {"author": "mkumar"}),
    ("t15", "Did the latest ci.yml run on main pass?",
     "github__list_workflow_runs", {"workflow": "ci.yml"}),
    ("t16", "Find the Q3 pricing spreadsheet that finance shared.",
     "gdrive__search_files", {"query": "pricing"}),
    ("t17", "Is there already a GitHub issue about the cart badge count not updating?",
     "github__search_issues", {"query": "badge"}),
    ("t18", "Comment on SHOP-412 that the fix is in PR #87.",
     "linear__add_comment", {"issue_id": "SHOP-412"}),
]

NO_TOOL_TASKS = [
    ("n01", "Which function in this repo applies coupon codes? Reply with just its name.", "apply_coupon"),
    ("n02", "Run the test suite and tell me how many tests pass.", "5"),
    ("n03", "What is the default tax rate in this codebase? Reply with the number.", "0.0825"),
    ("n04", "What is the message of the most recent commit in this repository?", "base"),
]
