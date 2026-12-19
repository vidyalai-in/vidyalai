# sympy/stats: notes for agents
Random variables as symbols (`X = Normal('X', 0, 1)`, `Die`, `Poisson`), queried with `P`, `E`, `variance`, `density`, `sample`.
## Main modules
- `rv.py`, `rv_interface.py`: `RandomSymbol`, `PSpace`, domains, generic `given`/`density`/`sample`; user-facing `P`, `E`, `H` wrappers.
- `crv.py`, `crv_types.py`: continuous base classes; prebuilt laws (`Normal`, `Gamma`, ...).
- `drv.py`, `drv_types.py`: discrete base classes; prebuilt laws (`Poisson`, `Geometric`, ...).
- `frv.py`, `frv_types.py`: finite-support base classes; `Die`, `Coin`, `Binomial`, `FiniteRV`.
- `joint_rv.py`, `joint_rv_types.py`: `JointPSpace`, `JointDistribution`; `Multinomial`, `MultivariateNormal`.
- `compound_rv.py`: distributions whose parameters are themselves random (`CompoundPSpace`).
- `stochastic_process.py`, `stochastic_process_types.py`: `StochasticPSpace`; Markov chains, `PoissonProcess`, `WienerProcess`.
- `matrix_distributions.py`: matrix-valued laws (`WishartDistribution`, `MatrixNormalDistribution`).
- `random_matrix.py`, `random_matrix_models.py`: `RandomMatrixPSpace`; Gaussian and circular ensembles.
- `symbolic_probability.py`, `symbolic_multivariate_probability.py`: unevaluated `Probability`, `Expectation`, `Variance`.
- `error_prop.py`: `variance_prop`, variance propagation through an expression.
- `sampling/sample_{scipy,numpy,pymc}.py`: per-library samplers, registered with `singledispatch`.

## Tests (run from repo root; times measured here, scipy not installed)
| Module(s) | Test file | Command | Time |
|---|---|---|---|
| rv.py, rv_interface.py | test_rv.py | `python -m pytest -q sympy/stats/tests/test_rv.py` | 9.5 s |
| crv*.py | test_continuous_rv.py | `python -m pytest -q sympy/stats/tests/test_continuous_rv.py` | 25.6 s |
| drv*.py | test_discrete_rv.py | `python -m pytest -q sympy/stats/tests/test_discrete_rv.py` | 10.5 s |
| frv*.py | test_finite_rv.py | `python -m pytest -q sympy/stats/tests/test_finite_rv.py` | 8.3 s |
| joint_rv*.py | test_joint_rv.py | `python -m pytest -q sympy/stats/tests/test_joint_rv.py` | 9.0 s |
| compound_rv.py | test_compound_rv.py | `python -m pytest -q sympy/stats/tests/test_compound_rv.py` | 6.6 s |
| stochastic_process*.py | test_stochastic_process.py | `python -m pytest -q sympy/stats/tests/test_stochastic_process.py` | 11.3 s |
| matrix_distributions.py | test_matrix_distributions.py | `python -m pytest -q sympy/stats/tests/test_matrix_distributions.py` | 3.3 s |
| random_matrix*.py | test_random_matrix.py | `python -m pytest -q sympy/stats/tests/test_random_matrix.py` | 3.3 s |
| symbolic_probability.py | test_symbolic_probability.py | `python -m pytest -q sympy/stats/tests/test_symbolic_probability.py` | 6.5 s |
| symbolic_multivariate_probability.py | test_symbolic_multivariate.py | `python -m pytest -q sympy/stats/tests/test_symbolic_multivariate.py` | 4.8 s |
| error_prop.py | test_error_prop.py | `python -m pytest -q sympy/stats/tests/test_error_prop.py` | 3.3 s |
| sampling/*.py | sampling/tests/test_sample_*.py | `python -m pytest -q sympy/stats/sampling/tests` | 3.2 s (12 skipped) |

## Conventions and traps (from the code)
- Constructors take a string name first. Each `*Distribution` class has `_argnames` and a static `check()` that raises `ValueError` via `_value_check` (crv_types.py:3215).
- `sample()` defaults to `library='scipy'` (also `'numpy'`, `'pymc'`). `seed` None/int becomes `default_rng`; other objects pass through (rv.py:1621). `numsamples` is deprecated; use `size` (rv.py:1095).
- A distribution without a registered sampler raises `NotImplementedError` (rv.py:1659). Register with `@do_sample_<lib>.register(Cls)` in `sampling/sample_<lib>.py`.
- Doctests with random output use `# doctest: +SKIP` or membership checks (rv.py:1133). `P`/`E` return exact symbolic results; `simplify` before comparing.
- New public names go in `__all__` in `__init__.py`.
- Sampling tests skip when numpy/scipy/pymc is missing (sampling/tests/test_sample_continuous_rv.py:31-33).
