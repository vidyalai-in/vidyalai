"""Part 16: which facts does each interview's intent.md state? One Haiku run per request, with Part 4's rubric and prompt.

    python s16_judge.py            -> s16/judge-haiku.jsonl
"""
from concurrent.futures import ThreadPoolExecutor

import s16_loop as X            # points s04_interview at this part's folder
import s04_judge as J
import sdlc_lab as L

J.PART = X.PART
J.docs = lambda cr, rep: {f"r{r}": X.intent(cr, r) for r in (0, 1, 2)}

if __name__ == "__main__":
    have = {r["cr"] for r in X.rows("judge-haiku.jsonl")}
    with ThreadPoolExecutor(2) as ex:
        list(ex.map(J.judge, [("haiku", cr, 0) for cr in L.HELD if cr not in have]))
