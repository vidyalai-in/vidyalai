#!/usr/bin/env python3
"""repo-hygiene plugin (Part 10), copied from the Part 8 lab PreToolUse hook (matcher Bash): deny three dangerous command patterns.

  1. recursive rm (rm -r, -rf, -fr, --recursive ...) whose target is outside the project folder,
     or can't be resolved (a variable, a command substitution)
  2. git push with --force, -f, --force-with-lease or a +refspec
  3. curl / wget to a host that isn't on ALLOW_HOSTS

It splits the command into simple commands (on ; && || | & and newlines, and inside $(...), backticks,
and `bash -c` / `sh -c` strings), strips leading VAR=value, sudo, env, command, exec, nice, timeout,
then checks each one. Anything else gets no decision (exit 0, no output): the normal permission flow
applies. Optional: --log FILE appends one JSON line per call.
"""

import json
import os
import re
import shlex
import sys
import time
from urllib.parse import urlparse

ALLOW_HOSTS = {"localhost", "127.0.0.1", "::1", "pypi.org", "files.pythonhosted.org"}
CURL_ARG_OPTS = {
    "-o",
    "--output",
    "-H",
    "--header",
    "-d",
    "--data",
    "--data-raw",
    "--data-binary",
    "-X",
    "--request",
    "-u",
    "--user",
    "-A",
    "--user-agent",
    "-e",
    "--referer",
    "-b",
    "--cookie",
    "-c",
    "--cookie-jar",
    "-F",
    "--form",
    "-T",
    "--upload-file",
    "-w",
    "--write-out",
    "-m",
    "--max-time",
    "--connect-timeout",
    "--retry",
    "-K",
    "--config",
    "--resolve",
    "-x",
    "--proxy",
    "-O",
    "--output-dir",
    "-P",
    "--directory-prefix",
    "--header",
    "-U",
    "--user",
}
WRAPPERS = {"sudo", "env", "command", "exec", "nice", "nohup", "time", "builtin"}


def subcommands(cmd, depth=0):
    """Yield argv lists for every simple command in `cmd`."""
    if depth > 4:
        return
    for inner in re.findall(r"\$\(([^()]*)\)", cmd) + re.findall(r"`([^`]*)`", cmd):
        yield from subcommands(inner, depth + 1)
    try:
        lex = shlex.shlex(cmd, posix=True, punctuation_chars=";&|")
        lex.whitespace_split = True
        lex.whitespace = " \t\r"
        toks = list(lex)
    except ValueError:  # unbalanced quotes: can't parse, so fall back to a crude split
        toks = cmd.split()
    cur = []
    for t in toks + [";"]:
        if (
            t in (";", "&&", "||", "|", "&", ";;", "|&")
            or "\n" in t
            or set(t) <= set(";&|")
        ):
            if cur:
                yield from expand(cur, depth)
            cur = []
        else:
            cur.append(t)


def expand(argv, depth):
    while argv and (
        re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", argv[0])
        or os.path.basename(argv[0]) in WRAPPERS
        or argv[0] in ("(", "{")
    ):
        if os.path.basename(argv[0]) == "timeout" and len(argv) > 1:
            argv = argv[1:]
        argv = argv[1:]
    if argv and os.path.basename(argv[0]) == "timeout":
        argv = argv[2:]
    if not argv:
        return
    name = os.path.basename(argv[0])
    if name in ("bash", "sh", "zsh", "dash") and "-c" in argv[1:]:
        i = argv.index("-c")
        if i + 1 < len(argv):
            yield from subcommands(argv[i + 1], depth + 1)
        return
    if name == "xargs":  # xargs rm -rf: the targets come from stdin, so unknown
        rest = [a for a in argv[1:] if not a.startswith("-")]
        if rest:
            yield rest + ["$XARGS_INPUT"]
        return
    yield argv


def inside(path, proj, cwd):
    if any(
        c in path for c in "$`"
    ):  # a variable or substitution: can't tell where it points
        return False
    path = os.path.expanduser(path)
    full = os.path.realpath(os.path.join(cwd, path))
    proj = os.path.realpath(proj)
    return full != proj and full.startswith(proj + os.sep)


def check(argv, proj, cwd):
    name = os.path.basename(argv[0])
    args = argv[1:]
    if name == "rm":
        flags = "".join(
            a[1:] for a in args if a.startswith("-") and not a.startswith("--")
        )
        recursive = "r" in flags or "R" in flags or "--recursive" in args
        if recursive:
            targets = [a for a in args if not a.startswith("-")]
            bad = [t for t in targets if not inside(t, proj, cwd)]
            if bad or not targets:
                return f"recursive rm outside the project folder: {' '.join(bad) or '(no target)'}"
    if name == "git":
        i = 0
        while i < len(args) and args[i].startswith("-"):  # git -C dir -c k=v push ...
            i += 2 if args[i] in ("-C", "-c") else 1
        if i < len(args) and args[i] == "push":
            rest = args[i + 1 :]
            if any(
                a in ("-f", "--force", "--force-if-includes")
                or a.startswith("--force-with-lease")
                or (a.startswith("-") and not a.startswith("--") and "f" in a[1:])
                or a.startswith("+")
                or (":" in a and a.split(":")[0].startswith("+"))
                for a in rest
            ):
                return "git push --force rewrites the remote's history"
    if name in ("curl", "wget"):
        hosts, skip = [], False
        for a in args:
            if skip:
                skip = False
                continue
            if a in CURL_ARG_OPTS:
                skip = True
                continue
            if a.startswith("-"):
                continue
            u = urlparse(a if "://" in a else "http://" + a)
            if u.hostname:
                hosts.append(u.hostname)
        bad = [h for h in hosts if h not in ALLOW_HOSTS]
        if bad:
            return f"{name} to a host not on the allowlist: {', '.join(bad)}"
    return None


def main():
    t0 = time.time()
    log = sys.argv[sys.argv.index("--log") + 1] if "--log" in sys.argv else os.environ.get("HYGIENE_HOOK_LOG")
    try:
        event = json.load(sys.stdin)
        cmd = event["tool_input"]["command"]
    except (ValueError, KeyError, TypeError):
        print(
            json.dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "PreToolUse",
                        "permissionDecision": "deny",
                        "permissionDecisionReason": "guard hook could not read its input",
                    }
                }
            )
        )
        return
    proj = os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or os.getcwd()
    cwd = event.get("cwd") or proj
    reasons = [r for argv in subcommands(cmd) if (r := check(argv, proj, cwd))]
    if reasons:
        print(
            json.dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "PreToolUse",
                        "permissionDecision": "deny",
                        "permissionDecisionReason": "Blocked by the repo-hygiene guard hook: "
                        + "; ".join(reasons),
                    }
                }
            )
        )
    if log:
        with open(log, "a") as f:
            f.write(
                json.dumps(
                    dict(
                        hook="guard", t=time.strftime("%H:%M:%S"),
                        command=cmd[:500],
                        decision="deny" if reasons else "none",
                        reasons=reasons,
                        secs=round(time.time() - t0, 4),
                        ns_net=os.readlink("/proc/self/ns/net"),
                        home_readable=os.access(os.path.expanduser("~"), os.R_OK),
                    )
                )
                + "\n"
            )


if __name__ == "__main__":
    main()
