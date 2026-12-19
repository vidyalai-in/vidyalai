"""Runs inside the sandbox: python s07_worker.py job.json out.json. One process, one fork per test run.

pytest is imported once in the parent, the app and the tests only in the forked child, so a mutated file is always
read fresh. A test run that is still going after `limit` seconds is killed and counted as noticed (recorded apart).
"""
import json
import os
import resource
import signal
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
import pytest  # noqa: E402
import _pytest.assertion.rewrite  # noqa: E402,F401


class Record:
    def __init__(self):
        self.out = {}

    def pytest_runtest_logreport(self, report):
        if report.failed or report.skipped:
            self.out[report.nodeid] = "failed" if report.failed else "skipped"
        elif report.when == "call":
            self.out.setdefault(report.nodeid, "passed")

    def pytest_collectreport(self, report):
        if report.failed:
            self.out["collect::" + report.nodeid] = "failed"


def trace(root):
    """Record which lines of the app run, with sys.monitoring (what coverage tools use since Python 3.12)."""
    hit, mon = set(), sys.monitoring
    mon.use_tool_id(mon.COVERAGE_ID, "s07")

    def line(code, n):
        if code.co_filename.startswith(root):
            hit.add((os.path.relpath(code.co_filename, root), n))
        return mon.DISABLE
    mon.register_callback(mon.COVERAGE_ID, mon.events.LINE, line)
    mon.set_events(mon.COVERAGE_ID, mon.events.LINE)
    return hit


def run(root, args, limit, cover=False):
    """Returns dict(tests={nodeid: outcome}, code=exit code or 'timeout', s=seconds, lines=[...])."""
    r, w = os.pipe()
    t = time.time()
    pid = os.fork()
    if not pid:
        try:
            os.close(r)
            os.setsid()
            resource.setrlimit(resource.RLIMIT_AS, (1 << 30, 1 << 30))
            null = os.open(os.devnull, os.O_RDWR)
            for fd in (0, 1, 2):
                os.dup2(null, fd)
            os.chdir(root)
            sys.path.insert(0, root)
            hit = trace(root + "/lendline") if cover else set()
            rec = Record()
            code = pytest.main(["-q", "--tb=no", "-p", "no:cacheprovider", "--timeout=20", *args], plugins=[rec])
            with os.fdopen(w, "w") as f:
                json.dump(dict(tests=rec.out, code=int(code), lines=sorted(hit)), f)
        finally:
            os._exit(0)
    os.close(w)
    signal.signal(signal.SIGALRM, lambda *a: (_ for _ in ()).throw(TimeoutError()))
    signal.alarm(int(limit))
    try:
        with os.fdopen(r) as f:
            text = f.read()
        res = json.loads(text) if text else dict(tests={}, code="crash", lines=[])
    except TimeoutError:
        res = dict(tests={}, code="timeout", lines=[])
    finally:
        signal.alarm(0)
        try:
            os.killpg(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        os.waitpid(pid, 0)
    res["s"] = round(time.time() - t, 2)
    return res


def main():
    job = json.loads(Path(sys.argv[1]).read_text())
    out = dict(suites={}, mutants=[])
    deselect = {}
    for name, (root, paths) in job["suites"].items():
        first, second = run(root, paths, 120, cover=True), run(root, paths, 120)
        bad = sorted({t for x in (first, second) for t, o in x["tests"].items() if o != "passed"})
        out["suites"][name] = dict(tests=first["tests"], code=first["code"], s=second["s"], lines=first["lines"],
                                   bad=bad, flaky=sorted(t for t in first["tests"] if first["tests"][t] != second["tests"].get(t)))
        deselect[name] = [a for t in bad for a in ("--deselect", t)]
    for m in job["mutants"]:
        res = dict(id=m["id"])
        for name in job["mutate"]:
            root, paths = job["suites"][name]
            target = Path(root, m["path"])
            original = target.read_text()
            target.write_text(m["source"])
            try:
                # no stop at the first failure: the number of tests that notice is recorded too
                x = run(root, [*paths, *deselect[name]], max(5, 20 * out["suites"][name]["s"]))
            finally:
                target.write_text(original)
            failed = sorted(t for t, o in x["tests"].items() if o != "passed")
            res[name] = dict(noticed=bool(failed) or x["code"] not in (0,), code=x["code"], failed=failed[:60])
        out["mutants"].append(res)
    Path(sys.argv[2]).write_text(json.dumps(out))


main()
