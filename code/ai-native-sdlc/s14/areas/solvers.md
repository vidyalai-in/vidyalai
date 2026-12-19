# sympy/solvers: agent notes

Purpose: solve algebraic, differential, recurrence, PDE, Diophantine and linear-programming problems.

## Main modules
- `solvers.py`: `solve()` (classic front end), `nsolve`, `checksol`, `solve_linear_system`, `det_quick`, `inv_quick`.
- `solveset.py`: `solveset` (set output, domain-aware), `linsolve`, `nonlinsolve`, `substitution`.
- `inequalities.py`: `reduce_inequalities` and the univariate, rational and absolute-value inequality solvers.
- `polysys.py`: `solve_poly_system`, `solve_triangulated`, `factor_system`.
- `recurr.py`: `rsolve` and `rsolve_poly`/`rsolve_ratio`/`rsolve_hyper`.
- `pde.py`: `pdsolve`, `classify_pde`, `pde_separate*`, `checkpdesol`.
- `simplex.py`: `lpmin`, `lpmax`, `linprog`.
- `decompogen.py`: `decompogen`, functional decomposition.
- `bivariate.py`, `deutils.py`: helpers (Lambert W; `ode_order`); no own test file, covered via `test_solvers.py` and `test_ode.py`.
- `ode/`: `dsolve`, `classify_ode`, `checkodesol`, `constantsimp` (`ode/ode.py`); `systems.py`, `lie_group.py`, `riccati.py`.
- `diophantine/diophantine.py`: `diophantine()` integer solutions.

## Tests and timings
Run one file at a time, never the whole suite. Times: wall-clock, one run each, including startup.
- solvers.py: `python -m pytest -q sympy/solvers/tests/test_solvers.py`, about 58 s
- solveset.py: `python -m pytest -q sympy/solvers/tests/test_solveset.py`, about 51 s
- inequalities.py: `python -m pytest -q sympy/solvers/tests/test_inequalities.py`, about 9 s
- polysys.py: `python -m pytest -q sympy/solvers/tests/test_polysys.py`, about 4 s
- pde.py: `python -m pytest -q sympy/solvers/tests/test_pde.py`, about 9 s
- recurr.py: `python -m pytest -q sympy/solvers/tests/test_recurr.py`, about 10 s
- simplex.py: `python -m pytest -q sympy/solvers/tests/test_simplex.py`, about 4 s
- decompogen.py: `python -m pytest -q sympy/solvers/tests/test_decompogen.py`, about 4 s
- nsolve: `python -m pytest -q sympy/solvers/tests/test_numeric.py`, about 3 s
- ode/ode.py: `python -m pytest -q sympy/solvers/ode/tests/test_ode.py`, about 26 s (other `ode/tests/` files not timed)
- constantsimp: `python -m pytest -q sympy/solvers/tests/test_constantsimp.py`, about 4 s
- diophantine/: `python -m pytest -q sympy/solvers/diophantine/tests/test_diophantine.py`, about 8 s

## Conventions and traps
- Every module starts with `from __future__ import annotations`; keep it.
- `solve()` output shape varies (list, dict or list of dicts) with the symbols and whether a system was solved (solvers.py:449-452). `dict=True` or `set=True` gives a uniform shape.
- `solve()` checks its answers by default (`check=True`, solvers.py:1258); `check=False` skips that.
- `solveset()` returns a set and defaults to `S.Complexes` (solveset.py:2391). If it cannot finish, it returns a `ConditionSet` instead of raising.
- `dsolve` hint names live in the `allhints` tuple (ode/ode.py:277); its order sets the default hint order (ode.py:1200-1201).
- `@slow` tests (e.g. test_recurr.py:108) are deselected by default (pyproject.toml:82); add `-m slow` to run them. `@XFAIL` tests are known failures, so `x` in output is expected.
- New public names must be imported in `solvers/__init__.py` and listed in its `__all__` (lines 45-76).
