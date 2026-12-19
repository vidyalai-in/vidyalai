# sympy/functions: notes for agents

Purpose: symbolic elementary, combinatorial and special functions. `__init__.py` re-exports the public ones through `__all__`.

## Main modules, tests, timing

Run from the repo root. Times are wall-clock (`time`) on this machine, including pytest startup. Never run the whole suite.

| Module | Holds | Test command | Time |
|---|---|---|---|
| `elementary/trigonometric.py` | sin, cos, tan, sec, csc, cot, asin..atan2, sinc | `python -m pytest -q sympy/functions/elementary/tests/test_trigonometric.py` | ~22 s |
| `elementary/hyperbolic.py` | sinh..acsch | `python -m pytest -q sympy/functions/elementary/tests/test_hyperbolic.py` | ~20 s |
| `elementary/exponential.py` | exp, exp_polar, log, LambertW | `python -m pytest -q sympy/functions/elementary/tests/test_exponential.py` | ~7 s |
| `elementary/complexes.py` | re, im, sign, Abs, arg, conjugate, polar_lift, principal_branch | `python -m pytest -q sympy/functions/elementary/tests/test_complexes.py` | ~5 s |
| `elementary/miscellaneous.py` | sqrt, root, cbrt, real_root, Min, Max, Rem | `python -m pytest -q sympy/functions/elementary/tests/test_miscellaneous.py` | ~4 s |
| `elementary/integers.py` | floor, ceiling, frac | `python -m pytest -q sympy/functions/elementary/tests/test_integers.py` | ~4 s |
| `elementary/piecewise.py` | Piecewise, piecewise_fold, piecewise_exclusive | `python -m pytest -q sympy/functions/elementary/tests/test_piecewise.py` | ~11 s |
| `combinatorial/factorials.py` | factorial, factorial2, rf, ff, binomial, subfactorial | `python -m pytest -q sympy/functions/combinatorial/tests/test_comb_factorials.py` | ~5 s |
| `combinatorial/numbers.py` | fibonacci, lucas, bernoulli, bell, catalan, harmonic, totient, mobius | `python -m pytest -q sympy/functions/combinatorial/tests/test_comb_numbers.py` | ~8 s |
| `special/gamma_functions.py` | gamma, loggamma, polygamma, digamma, lowergamma, uppergamma | `python -m pytest -q sympy/functions/special/tests/test_gamma_functions.py` | ~6 s |
| `special/error_functions.py` | erf family, Ei, expint, Si, Ci, fresnels, owens_t | `python -m pytest -q sympy/functions/special/tests/test_error_functions.py` | ~9 s |
| `special/bessel.py` | besselj/y/i/k, hankel1/2, spherical jn/yn, airy | `python -m pytest -q sympy/functions/special/tests/test_bessel.py` | ~22 s |
| `special/hyper.py` | hyper, meijerg, appellf1 | `python -m pytest -q sympy/functions/special/tests/test_hyper.py` | ~4 s |
| `special/polynomials.py` | legendre, hermite, chebyshevt/u, laguerre, gegenbauer, jacobi | `python -m pytest -q sympy/functions/special/tests/test_spec_polynomials.py` | ~4 s |
| `special/delta_functions.py` | DiracDelta, Heaviside | `python -m pytest -q sympy/functions/special/tests/test_delta_functions.py` | ~4 s |
| `special/zeta_functions.py` | zeta, polylog, lerchphi, stieltjes, riemann_xi | `python -m pytest -q sympy/functions/special/tests/test_zeta_functions.py` | ~7 s |

## Conventions and traps

- Functions subclass `DefinedFunction` (`sympy.core.function`), not `Function`: e.g. `class ExpBase(DefinedFunction)` at `elementary/exponential.py:40`.
- `nargs` fixes arity where needed (`special/bessel.py:1473`).
- `eval(cls, ...)` returns `None` to leave a call unevaluated (`elementary/exponential.py:351`).
- `fdiff(argindex)` returns the derivative and raises `ArgumentIndexError` for other argument indices (`elementary/exponential.py:256-263`).
- Rewrites are methods named `_eval_rewrite_as_<Name>`, used by `.rewrite(Name)` (e.g. `elementary/exponential.py:595`).
- A new public name needs an import in `__init__.py` and an entry in `__all__` (`__init__.py:56-75`). `ln` is just `ln = log` in `__init__.py`.
- `sqrt` is a function in `miscellaneous.py` that returns `Pow(arg, S.Half)` (line 157), not a class.
- `exp_polar` is a separate class from `exp` with polar, branch-aware semantics (`elementary/exponential.py:149`). Do not swap one for the other.
- `Heaviside` takes `H0` (default `S.Half`) as its value at zero (`special/delta_functions.py:483`).
- `elementary/_trigonometric_special.py` holds exact special-angle helpers, imported by `trigonometric.py:19`.
- `benchmarks/` folders hold `bench_*.py` scripts, not tests.
