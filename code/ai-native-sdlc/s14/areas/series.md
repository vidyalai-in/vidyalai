# sympy/series — notes for agents

Purpose: series expansions, limits, big-O (`Order`), sequences, formal power series, Fourier series, Pade approximants, residues, convergence acceleration.

## Main modules and their tests

Timings are wall-clock from runs in this session. Only per-module test files were run, never the full suite.

| Module | What it holds | Test command | Time |
|---|---|---|---|
| `order.py` | `Order` class, `O` alias | `python -m pytest -q sympy/series/tests/test_order.py` | 7.8 s |
| `series.py` | `series()` wrapper (calls `Expr.series`) | `python -m pytest -q sympy/series/tests/test_series.py` | 10.3 s |
| `limits.py` | `limit()`, `Limit` class, heuristics | `python -m pytest -q sympy/series/tests/test_limits.py` | 98 s |
| `gruntz.py` | Gruntz MRV algorithm used for limits | `python -m pytest -q sympy/series/tests/test_gruntz.py` | 11.4 s |
| `formal.py` | `fps()`, `FormalPowerSeries*` classes | `python -m pytest -q sympy/series/tests/test_formal.py` | 8.7 s |
| `sequences.py` | `SeqBase`, `SeqFormula`, `SeqPer`, `SeqAdd`, `SeqMul`, `sequence()` | `python -m pytest -q sympy/series/tests/test_sequences.py` | 2.9 s |
| `limitseq.py` | `limit_seq`, `difference_delta` | `python -m pytest -q sympy/series/tests/test_limitseq.py` | 10.0 s |
| `fourier.py` | `fourier_series()`, `FourierSeries` | `python -m pytest -q sympy/series/tests/test_fourier.py` | 4.4 s |
| `approximants.py` | Pade approximants | `python -m pytest -q sympy/series/tests/test_approximants.py` | 3.4 s |
| `residues.py` | `residue()` | `python -m pytest -q sympy/series/tests/test_residues.py` | 6.6 s |
| `acceleration.py` | `richardson`, `shanks` (no own test file) | tested in `test_series.py` | — |
| `kauers.py` | `finite_diff` helpers | `python -m pytest -q sympy/series/tests/test_kauers.py` | 2.9 s |
| `aseries.py` | thin wrapper over `Expr.aseries` | `python -m pytest -q sympy/series/tests/test_aseries.py` | 7.9 s |
| `series_class.py` | `SeriesBase`, base for formal and Fourier series | no own test file | — |

Also: `test_nseries.py` (10.6 s) and `test_lseries.py` (4.4 s) cover `Expr.nseries`/`lseries`; `test_demidovich.py` (4.9 s) covers `limit`. Doctests: `python bin/doctest sympy/series/<file>.py` (ran OK for `kauers.py` and `acceleration.py`, 5 s).

## Conventions and traps (as found in the code)

- Every module starts with `from __future__ import annotations`.
- `O` is an alias for `Order` (`__init__.py`); `__init__.py`'s `__all__` is the public export list. Only `fps` and `fourier_series` are re-exported from the formal and Fourier modules; import other names (e.g. `FormalPowerSeries`, `richardson`) from their modules.
- `series.py` and `aseries.py` only forward to `Expr.series` and `Expr.aseries` in `sympy/core/expr.py`. `lseries` and `nseries` are also `Expr` methods there, so their logic lives outside this folder.
- `limit()` is `Limit(e, z, z0, dir).doit(deep=False)`. Heuristics run first; Gruntz is the fallback (see `limits.py` docstring and `Limit.doit`).
- For `z0 = oo`, `limits.py` flips `cdir` before computing the leading term; the code comment says `oo-` should become `0+`.
- `limits.py` rewrites `factorial` to `gamma` only when `z0` is non-negative; the comment gives the reason (factorial is zero for negative inputs).
- `gruntz.py` and `residues.py` use the `timethis` decorator from `sympy/utilities/timeutils.py`. It only wraps the function when the name is enabled in `_do_timings`.
- `approximants.py` marks its public functions with `@public`.
- `fourier.py` sets `__doctest_requires__` so the `fourier_series` doctest needs matplotlib.
- Known failures in tests use `XFAIL` from `sympy.testing.pytest` (e.g. `test_order.py`).
- `benchmarks/` holds `bench_limit.py` and `bench_order.py`; these are not run by the test files.
