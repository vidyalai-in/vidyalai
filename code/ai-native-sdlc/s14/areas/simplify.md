# sympy/simplify — agent notes

Purpose: rewrite expressions into equivalent shorter or canonical forms, and do common-subexpression elimination (`cse`).

## Main modules

Test times are wall-clock from one sequential run each, including about 3 s of Python/pytest startup.

- `simplify.py`: `simplify()` driver, `nsimplify`, `separatevars`, `posify`, `signsimp`, `logcombine`. Test: `tests/test_simplify.py`, `python -m pytest -q sympy/simplify/tests/test_simplify.py`, 13.0 s.
- `trigsimp.py`: `trigsimp`, `exptrigsimp`, `trigsimp_old`, Groebner variant. Test: `tests/test_trigsimp.py`, `python -m pytest -q sympy/simplify/tests/test_trigsimp.py`, 12.5 s.
- `fu.py`: rule functions `TR0`..`TR22` and `fu()`, which applies rules to minimise a `measure`. Test: `tests/test_fu.py`, `python -m pytest -q sympy/simplify/tests/test_fu.py`, 4.3 s.
- `radsimp.py`: `radsimp`, `rad_rationalize`, `collect`, `rcollect`, `collect_abs`, `fraction`, `numer`, `denom`. Test: `tests/test_radsimp.py`, `python -m pytest -q sympy/simplify/tests/test_radsimp.py`, 5.0 s.
- `powsimp.py`: `powsimp`, `powdenest`. Test: `tests/test_powsimp.py`, `python -m pytest -q sympy/simplify/tests/test_powsimp.py`, 3.6 s.
- `ratsimp.py`: `ratsimp`, `ratsimpmodprime`. Test: `tests/test_ratsimp.py`, `python -m pytest -q sympy/simplify/tests/test_ratsimp.py`, 2.8 s.
- `gammasimp.py`: `gammasimp`; `combsimp.py`: `combsimp`, built on gammasimp. Tests: `tests/test_gammasimp.py` (`python -m pytest -q sympy/simplify/tests/test_gammasimp.py`, 3.5 s) and `tests/test_combsimp.py` (`python -m pytest -q sympy/simplify/tests/test_combsimp.py`, 3.2 s).
- `hyperexpand.py`: expands hyper and Meijer-G functions into named functions via formula tables. Test: `tests/test_hyperexpand.py`, `python -m pytest -q sympy/simplify/tests/test_hyperexpand.py`, 15.3 s. `tests/test_function.py` covers `Hyper_Function`.
- `sqrtdenest.py`: `sqrtdenest`. Test: `tests/test_sqrtdenest.py`, `python -m pytest -q sympy/simplify/tests/test_sqrtdenest.py`, 4.3 s.
- `cse_main.py`: `cse()` and helpers. Test: `tests/test_cse.py`, `python -m pytest -q sympy/simplify/tests/test_cse.py`, 4.7 s. `cse_opts.py` (pre/post traversal hooks) has no test file of its own.
- `_cse_diff.py`: CSE-based differentiation. Imported only by its test. Test: `tests/test_cse_diff.py`, `python -m pytest -q sympy/simplify/tests/test_cse_diff.py`, 3.4 s.
- `epathtools.py`: `epath` / `EPath` path-based access. Test: `tests/test_epathtools.py`, `python -m pytest -q sympy/simplify/tests/test_epathtools.py`, 3.0 s.

Run from the repo root. Never run the full suite.

## Conventions and traps

- `__init__.py` re-exports a fixed `__all__`. Names not listed there, such as `collect_abs` and `trigsimp_old`, must be imported from their module.
- Several modules import other sympy packages inside function bodies to avoid import cycles: `radsimp.py` (nsimplify, powsimp), `simplify.py` (units), `trigsimp.py` (separatevars), `hyperexpand.py` (solve), `fu.py` (signsimp). Keep such imports local.
- `combsimp.py` imports the private `_gammasimp` from `gammasimp.py`.
- `simplify()` returns the input unchanged if the result is longer than `ratio` times the input (default 1.7). The default `measure` is `count_ops`. The result is `doit()`-ed unless `doit=False`.
- If the object defines `_eval_simplify`, `simplify()` hands the whole call to it (simplify.py:628-630).
- After `signsimp` and `collect_abs`, a non-Basic or argument-less result is returned as-is (simplify.py:633-635).
- `rational=True` converts Floats to Rationals first. `rational=None` also converts the result back to Float.
- `fu(rv, measure=...)` defaults to `(L(x), count_ops)`. `TR*` functions are single rewrite rules; `fu` recurses into arguments with the same measure (fu.py:1654).
- Hyperexpand formula tables are built lazily on first use via the `_collection` global (hyperexpand.py:1952-1999), so the first call is slower.
- `pyproject.toml` sets `addopts = "-m 'not slow and not tooslow'"`, so `@slow` tests are deselected by default (14 in test_hyperexpand, 1 in test_simplify). Passing `-o addopts=` should include them (not run here).
- Docstring `>>>` examples are run by SymPy's doctest runner, not by the pytest commands above. Not run here.
