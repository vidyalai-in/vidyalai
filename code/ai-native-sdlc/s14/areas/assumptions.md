# sympy/assumptions: agent notes

Purpose: the assumptions system. Provides the `Q` predicate keys, `ask()` (True/False/None truth queries), `refine()` (symbolic simplification), and SAT-based fallbacks (`satask`, `lra_satask`).

Test command pattern: `python -m pytest -q sympy/assumptions/tests/<file>`. Wall times measured here; never run the whole suite.

| Module | What it holds | Exact test command | Wall time |
|---|---|---|---|
| `ask.py` | `Q` (`AssumptionKeys`), `ask()`, `_ask_recursive`, `_ask_single_fact` | `python -m pytest -q sympy/assumptions/tests/test_query.py` | 19 s |
| `facts.py`, `ask_generated.py` | Known facts between predicates; `ask_generated.py` is the generated cache of them | `python -m pytest -q sympy/assumptions/tests/test_query.py` | 19 s |
| `assume.py` | `Predicate`, `AppliedPredicate`, `AssumptionsContext`, `assuming` | `python -m pytest -q sympy/assumptions/tests/test_context.py` | 3 s |
| `cnf.py` | `CNF`, `EncodedCNF`, `Literal`, `OR`, `AND` (internal) | `python -m pytest -q sympy/assumptions/tests/test_query.py` | 19 s |
| `satask.py` | `satask()`, SAT-based query | `python -m pytest -q sympy/assumptions/tests/test_satask.py` | 6 s |
| `sathandlers.py` | `ClassFactRegistry` and fact-rule helpers for `satask` | `python -m pytest -q sympy/assumptions/tests/test_sathandlers.py` | 5 s |
| `reasoning_engine.py` | `ReasoningEngine`, used by `satask.py` (no own test file) | `python -m pytest -q sympy/assumptions/tests/test_satask.py` | 6 s |
| `lra_satask.py` | `lra_satask()`, linear real arithmetic queries | `python -m pytest -q sympy/assumptions/tests/test_rel_queries.py` | 13 s |
| `refine.py` | `refine()` and `handlers_dict` | `python -m pytest -q sympy/assumptions/tests/test_refine.py` | 14 s |
| `wrapper.py` | `AssumptionsWrapper`, `is_infinite`, etc. | `python -m pytest -q sympy/assumptions/tests/test_wrapper.py` | 4 s |
| `handlers/` | Multipledispatch query handlers per predicate | `python -m pytest -q sympy/assumptions/tests/test_query.py` and `python -m pytest -q sympy/assumptions/tests/test_matrices.py` | 19 s and 7 s |
| `predicates/` | Predicate classes (declarations only) | `python -m pytest -q sympy/assumptions/tests/test_query.py` | 19 s |
| `relation/` | `BinaryRelation`, equality and inequality predicates | `python -m pytest -q sympy/assumptions/tests/test_rel_queries.py` | 13 s |

Conventions and traps (all from the code):
- `ask_generated.py` says "Do NOT manually edit". After changing `facts.py` or `_generate_assumption_rules()` in `sympy/core/assumptions.py`, regenerate with `python bin/ask_update.py` from the repo root.
- `AssumptionKeys` (`ask.py`) must hold only predicate properties; the SAT code reads them as `Q` attributes (comment at `ask.py:21-23`).
- Predicate objects are memoized (`memoize_property`, `ask.py:16-18`) because handlers are registered on them. Do not construct duplicate predicate instances.
- Each `Q` property imports its predicate class inside its body (`ask.py:33` onward). `handlers/__init__.py` does not import the handler modules, to avoid circular imports, so a handler module loads when its key is first accessed.
- Handlers are registered with `@XPredicate.register(Type)`. Number handlers are named `_XPredicate_number` (e.g. `handlers/ntheory.py:22`).
- A handler returns `None` for "unknown". `_ask_recursive` only uses non-`None` results.
- `ask()` order: single-fact lookup, then the handler via `_eval_ask`, then `satask`, then `lra_satask` (`UnhandledInput` becomes `None`). `satask`/`lra_satask` are imported inside `ask()`; keep them there.
- `ask()` ANDs `context` (default `global_assumptions`) into the assumptions, and raises `ValueError` on inconsistent assumptions.
- `refine()` dispatches through `handlers_dict` in `refine.py` keyed by class name; other modules add entries (e.g. `matrices/expressions/matmul.py:524`).
- `get_all_known_*` getters are `@cacheit`, so callers share the returned objects. `ask()` builds a new `EncodedCNF` from them rather than mutating them.
- Some test files deselect one slow test by default (root `conftest.py`), so pytest reports "1 deselected".
