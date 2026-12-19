# sympy/integrals: agent notes

Symbolic integration (`integrate`, `Integral`) and integral transforms (Laplace, Fourier, Mellin, Hankel, sine/cosine).

## Main modules

Test command pattern: `python -m pytest -q sympy/integrals/tests/<file>`. Times are pytest's reported wall time from one run each (WSL2). Never run the whole suite.

| Module | Holds | Test file (command) | Time |
|---|---|---|---|
| `integrals.py` | `integrate`, `Integral.doit` dispatch, `line_integrate` | `test_integrals.py` + `test_lineintegrals.py` | 79 s (both) |
| `manualintegrate.py` | Step-by-step rule classes, `integral_steps`, `manualintegrate` | `test_manual.py` | 19 s |
| `risch.py` | Risch algorithm, `risch_integrate`, `NonElementaryIntegral` | `test_risch.py` | 7 s |
| `rde.py` | Risch differential equation solver | `test_rde.py` | 0.7 s |
| `prde.py` | Parametric Risch differential equation solver | `test_prde.py` | 1.0 s |
| `heurisch.py` | Heuristic fallback integrator | `test_heurisch.py` | 14 s |
| `meijerint.py` | Integration via Meijer G-functions | `test_meijerint.py` | 25 s |
| `rationaltools.py` | `ratint` for rational functions | `test_rationaltools.py` | 2.2 s |
| `trigonometry.py` | `trigintegrate` | `test_trigonometry.py` | 0.5 s |
| `intpoly.py` | `polytope_integrate` over 2D/3D polytopes | `test_intpoly.py` | 0.8 s |
| `quadrature.py` | Gauss quadrature nodes and weights | `test_quadrature.py` | 0.6 s |
| `transforms.py` | Mellin, Fourier, sine, cosine, Hankel and inverses | `test_transforms.py` | 20 s |
| `laplace.py` | Laplace and inverse Laplace transforms | `test_laplace.py` | runs 0 tests (see below) |
| `deltafunctions.py` | `deltaintegrate` for DiracDelta/Heaviside | `test_deltafunctions.py` | 0.5 s |
| `singularityfunctions.py` | `singularityintegrate` | `test_singularityfunctions.py` | 0.3 s |

`benchmarks/` holds `bench_*`/`timeit_*` functions for asv-style timing, not tests. Do not collect them with pytest.

## Conventions and traps

- `integrate()` accepts at most one of `manual`, `meijerg`, `risch`, `heurisch` set to True (`integrals.py:668`).
- `risch=True` is only valid for indefinite integrals; a definite limit raises `ValueError` (`integrals.py:686`).
- `conds` must be `'separate'`, `'piecewise'` or `'none'`; default is `'piecewise'` (`integrals.py:664`, `:681`).
- A non-elementary result comes back as `NonElementaryIntegral`, an `Integral` subclass, not an exception (`risch.py:1754`).
- `laplace_transform` defaults to `noconds=False` and returns `(F, a, cond)`; pass `noconds=True` for `F` alone. Matrix input with conditions emits a deprecation warning (`laplace.py:1427-1440`).
- `_eval_integral` imports `risch` and `manualintegrate` inside the function body (`integrals.py:1152-1153`). Keep backend imports local the same way to avoid import cycles.
- `pyproject.toml:82` sets `addopts = "-m 'not slow and not tooslow'"`, so `@slow` and `@tooslow` tests are deselected by default. Select them with `python -m pytest -q -m slow <file>`.
- All five tests in `test_laplace.py` are `@slow`, so its default run executes nothing (reports "5 deselected").
- `test_failing_integrals.py` marks known-failing integrals with `@XFAIL`; these are expected failures.
