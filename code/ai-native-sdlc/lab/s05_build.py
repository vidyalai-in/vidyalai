"""Part 5, demo 1: the same change request built from different written inputs, graded by the hidden tests.

    python s05_build.py haiku intent,spec,full 0,1 [cr01,...]
    python s05_build.py sonnet intent,spec 0

Arms: ticket (Part 1's baseline runs, not repeated here), intent (ticket + Part 4's intent.md),
spec (ticket + the spec.md written from that intent and the policies), full (ticket + every fact, an upper bound).
"""
import sys
from concurrent.futures import ThreadPoolExecutor

import sdlc_lab as L
from s05_specs import OUT, PART, intent

MODELS = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5"}
POINT = {
    "intent": "\n\nThe requester was interviewed, and what they want is written down in `changes/{cr}/intent.md`. Read it first and follow it.",
    "spec": "\n\nThe requirements for this change are written down in `changes/{cr}/spec.md`. Read it first and follow it.",
    "full": "\n\nThe rules for this change are written down in `changes/{cr}/rules.md`. Read it first and follow it.",
}


def inputs(arm, cr, rep):
    """(prompt, extra files committed in the work dir)"""
    text = {"intent": lambda: ("intent.md", intent(cr, rep)),
            "spec": lambda: ("spec.md", (OUT / "specs" / f"{cr}-r{rep}.md").read_text()),
            "full": lambda: ("rules.md", "# Rules\n\n" + L.fact_lines(cr) + "\n")}[arm]()
    return L.ticket(cr).rstrip() + POINT[arm].format(cr=cr) + L.ASK, {f"changes/{cr}/{text[0]}": text[1]}


def go(job):
    arm, model, cr, rep = job
    if L.done(PART, arm, cr, rep, model):
        return None
    prompt, files = inputs(arm, cr, rep)
    r = L.run_cr(PART, arm, cr, prompt, rep, model, files=files)
    g = r["grade"]
    print(arm, model[7:13], cr, f"r{rep}", f"{g['passed']}/{g['total']}", g["kinds"], "old", g["old_ok"],
          f"{r['wall_s']:.0f}s ${r['run_cost_usd'] or 0:.3f} turns {r['num_turns']}", "sandbox", r["sandbox_enabled"],
          "ERROR " + str(r["subtype"]) if r["is_error"] else "", g["tail"][-200:], flush=True)
    return r["is_error"]


if __name__ == "__main__":
    model, arms = MODELS[sys.argv[1]], sys.argv[2].split(",")
    crs = sys.argv[4].split(",") if len(sys.argv) > 4 else L.DEV
    # arms interleaved within each request, so drift in the service can't favor one of them
    jobs = [(a, model, cr, rep) for rep in map(int, sys.argv[3].split(",")) for cr in crs for a in arms]
    with ThreadPoolExecutor(2) as ex:
        for err in ex.map(go, jobs):
            if err:
                ex.shutdown(cancel_futures=True)
                sys.exit("stopped: a run returned an error")
