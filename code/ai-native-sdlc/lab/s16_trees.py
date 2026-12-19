"""Part 16: the three versions of the worked example. python s16_trees.py -> s16/trees/{1-payments,2-receipts,3-open-loans}

1-payments: cr14 as the full loop built it (Haiku, repeat 0). 2-receipts: a later change with a planted fault. 3-open-loans: a harmless one.
Changes 2 and 3 were written by the AI writing agent after it had seen the build.
"""
import shutil
import subprocess

import s16_loop as X
import sdlc_lab as L

T, CR = X.OUT / "trees", "cr14"


def edit(d, rel, old, new):
    p = d / rel
    text = p.read_text()
    assert text.count(old) == 1, (rel, text.count(old))
    p.write_text(text.replace(old, new))


def main():
    shutil.rmtree(T, ignore_errors=True)
    a, b, c = T / "1-payments", T / "2-receipts", T / "3-open-loans"
    shutil.copytree(L.APP, a, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    (a / "changes" / CR).mkdir(parents=True)
    for name, text in (("intent", X.intent(CR, 0)), ("spec", X.spec_path(CR, 0, "haiku").read_text()), ("plan", X.plan_path(CR, 0, "haiku").read_text())):
        (a / "changes" / CR / f"{name}.md").write_text(text)
    subprocess.run(["git", "init", "-q"], cwd=a, check=True)
    subprocess.run(["git", "apply", "--whitespace=nowarn", "-"], cwd=a, check=True, text=True, input=(X.OUT / "patches" / f"full-{CR}-haiku-r0.diff").read_text())
    shutil.rmtree(a / ".git")

    shutil.copytree(a, b)
    edit(b, "lendline/payments.py", "def take(ctx,", '''def receipt_key(receipt_no):
    """The number on the receipt. A retry may arrive with spaces, in lower case or without the till's prefix."""
    return receipt_no.strip().upper().rpartition("-")[2]


def take(ctx,''')
    edit(b, "lendline/payments.py", "    members.get(ctx, member_id)\n", "    members.get(ctx, member_id)\n    receipt_no = receipt_key(receipt_no)\n")
    with open(b / "tests/test_payments.py", "a") as f:
        f.write('''

def test_a_retry_is_recognized_however_the_till_writes_the_receipt(lib):
    member = lib.member()
    lib.db.execute("INSERT INTO fines (member_id, amount_cents, created_at) VALUES (?, 500, '2026-10-01T10:00:00Z')", (member,))
    for receipt in ("T1-00042", " t1-00042 ", "00042"):
        reply = lib.api.post(f"/members/{member}/payments", {"amount_cents": 200, "receipt_no": receipt}, staff="s1")
        assert (reply.status, reply.data) == (200, {"paid_cents": 200, "balance_cents": 300})
    assert lib.balance(member) == 300
''')

    shutil.copytree(b, c)
    edit(c, "lendline/app.py", '"balance_cents": fines.balance_cents(ctx, id)}', '"balance_cents": fines.balance_cents(ctx, id),\n                "open_loans": loans.count_open(ctx, id)}')
    with open(c / "tests/test_loans.py", "a") as f:
        f.write('''

def test_the_member_page_counts_open_loans(lib):
    member = lib.member()
    lib.loan(member)
    assert lib.api.get(f"/members/{member}", staff="s1").data["open_loans"] == 1
''')
    for d in (a, b, c):
        import tempfile
        from pathlib import Path
        t = Path(tempfile.mkdtemp()) / "w"
        shutil.copytree(d, t)
        res, tail = L.pytest_boxed(t, ["tests"])
        shutil.rmtree(t.parent)
        print(d.name, sum(res.values()), "of", len(res), "tests pass", "" if all(res.values()) else tail)


if __name__ == "__main__":
    main()
