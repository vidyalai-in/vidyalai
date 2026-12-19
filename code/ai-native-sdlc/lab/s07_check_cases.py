"""Before any model run: does every case behave as designed? One failing test, the right hidden verdicts."""
import shutil
import tempfile
from pathlib import Path

import sdlc_lab as L
import s07_cases as C


def tree(over):
    d = Path(tempfile.mkdtemp(prefix="s07-case-")) / "w"
    shutil.copytree(L.APP, d, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    for p, t in over.items():
        (d / p).parent.mkdir(parents=True, exist_ok=True)
        (d / p).write_text(t)
    return d


if __name__ == "__main__":
    for case in C.CASES:
        topic, side = case.rsplit("-", 1)
        d = tree(C.files(case))
        res, _ = L.pytest_boxed(d, ["tests"])
        failed = [k.split("::")[1] for k, v in res.items() if not v]
        if side == "silent":
            print(case, "failing tests:", failed, "| policy:", C.files(case)["docs/policies/lending.md"].split("\n1. ")[1].replace("\n", " / "))
            shutil.rmtree(d.parent)
            continue
        ok = []
        for over in (C.files(case), C.right_code(case), C.wrong_code(case)):
            e = tree(over)
            (e / "tests/test_rule.py").write_text(C.GRADE[topic][side])
            r, tail = L.pytest_boxed(e, ["tests/test_rule.py"])
            ok.append(bool(r) and all(r.values()))
            shutil.rmtree(e.parent)
        print(case, "failing tests:", failed, "| hidden test on start, right, wrong code:", ok,
              "OK" if failed == [C.TARGET[topic][1]] and ok == [side == "test", True, False] else "PROBLEM")
        shutil.rmtree(d.parent)
