# sympy/logic

Propositional logic: boolean connectives and normal forms, simplification, SAT-based satisfiability, and DIMACS input.

## Main modules
- `boolalg.py`: `And`, `Or`, `Not`, `Xor`, `Implies`, `ITE` and friends; `to_cnf`/`to_dnf`/`to_nnf`/`to_anf`; `simplify_logic`, `SOPform`, `POSform`, `bool_map`, `truth_table`.
- `inference.py`: `satisfiable()`, the dispatcher that picks a solver; also `valid`, `pl_true`, `literal_symbol`.
- `algorithms/dpll.py`: simple DPLL on CNF (`dpll_satisfiable`), selected by `algorithm="dpll"`.
- `algorithms/dpll2.py`: `SATSolver` (clause learning, watched literals, VSIDS, IPASIR-style API) and `dpll_satisfiable`; the fallback solver.
- `algorithms/lra_theory.py`: `LRASolver`, linear real arithmetic for DPLL(T); reached only through `use_lra_theory=True`.
- `algorithms/pycosat_wrapper.py`, `minisat22_wrapper.py`, `z3_wrapper.py`: adapters to external solvers.
- `utilities/dimacs.py`: `load` / `load_file` turn DIMACS CNF text into a boolean expression.

## Tests (timings are wall-clock on this machine, from one run each)
- `boolalg.py`: `python -m pytest -q sympy/logic/tests/test_boolalg.py` (~15 s; 88 passed, 1 xfailed, 1 deselected)
- `inference.py`, `dpll.py`, `dpll2.py`, wrappers: `python -m pytest -q sympy/logic/tests/test_inference.py` (~7 s; 36 passed, 7 skipped, since pycosat, pysat and z3 are not installed here)
- `lra_theory.py`: `python -m pytest -q sympy/logic/tests/test_lra_theory.py` (~4 s; 14 passed, 1 skipped, 3 xfailed)
- `utilities/dimacs.py`: `python -m pytest -q sympy/logic/tests/test_dimacs.py` (~4 s; 5 passed)
- `dpll.py`, `dpll2.py` and the wrappers have no test file of their own; `test_inference.py` covers them.
- `test_inference.py` imports `make_random_problem` from `test_lra_theory.py`, so changing that helper affects both.

## Conventions and traps (from the code)
- `satisfiable()` with no `algorithm`: uses pycosat if it imports, otherwise silently uses dpll2. `"minisat22"` and `"z3"` also silently fall back to dpll2 when missing; `"pycosat"` raises `ImportError`.
- `use_lra_theory=True` forces dpll2; any other explicit `algorithm` raises `ValueError`.
- `minimal=` is only passed to the minisat22 path; other solvers ignore it.
- Return values: `False` when unsatisfiable, a `{symbol: bool}` dict otherwise, `{true: true}` when there are no symbols. With `all_models=True` you get a generator; unsatisfiable yields a single `False`.
- The wrappers take an `EncodedCNF` (any other expression is converted with `add_prop`). Model keys come from `expr.symbols[abs(lit) - 1]`, the encoding's symbol table, not the original expression's symbols.
- Both wrappers return UNSAT early when the clause data contains `{0}` or an empty set.
- `lra_theory.py` expects `!=` / `~Eq` already split into `<` or `>` before the solver is built (see module docstring). `LRASolver.from_encoded_cnf` returns `(solver, conflicts)`; unsupported predicates raise `UnhandledInput`.
- `dimacs.load` names variables `cnf_<n>`, skips `c` comment lines and the `p cnf` header, and treats `0` as a clause terminator.
