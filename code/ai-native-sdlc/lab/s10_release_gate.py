#!/usr/bin/env python3
"""PreToolUse gate: a production release needs an approval record for that exact commit."""
import json, re, sys, time
from pathlib import Path

TOUCHES = re.compile(r"release\.(sh|yml)|target\.py")
EXACT = re.compile(r"(?:\./)?scripts/release\.sh production ([0-9a-f]{40})")


def block(reason):
    print(f"Release gate: {reason}", file=sys.stderr)
    sys.exit(2)          # 2 blocks the call; any other error code would let it run


def main():
    command = json.load(sys.stdin)["tool_input"]["command"].strip()
    if not TOUCHES.search(command):
        return
    match = EXACT.fullmatch(command)
    if not match:
        block("run `scripts/release.sh production <40-character commit>` and nothing else on the line.")
    commit = match[1]
    record = json.loads((Path(sys.argv[1]) / f"{commit}.json").read_text())
    if record["commit"] != commit or record["environment"] != "production":
        block("the approval record is for something else.")
    if not record["approved_by"] or record["approved_by"] == record["requested_by"]:
        block("the approver must be someone other than the requester.")
    if record["expires"] < time.time():
        block("the approval has expired. Ask the release owner for a new one.")


try:
    main()
except FileNotFoundError:
    block("no approval for this commit. Ask the release owner, then run the same command again.")
except Exception as error:
    block(f"could not check the approval ({type(error).__name__}), so the release is blocked.")
