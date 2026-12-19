# sympy/core: agent notes

The object model of SymPy: `Basic`/`Expr`, numbers, symbols, Add/Mul/Pow, functions, relationals, `sympify`, assumptions, caching and global evaluation flags.

Run tests from the repo root. Run only the file for the module you change. Times are pytest's own (`X passed in Ys`) from one run on this machine; wall time adds about 2-3 s of startup.

| Module | Holds | Test file and exact command | pytest time |
|---|---|---|---|
| `basic.py` | `Basic`: `_args`, `args`, `func`, hashing, `subs`, `xreplace` | `python -m pytest -q sympy/core/tests/test_basic.py` | 0.58 s |
| `expr.py` | `Expr`, `AtomicExpr`: operators, `expand`, `series`, `equals` | `python -m pytest -q sympy/core/tests/test_expr.py` | 4.35 s |
| `numbers.py` | `Number`, `Float`, `Rational`, `Integer`, constants (`Pi`, `Exp1`, `NaN`, ...) | `python -m pytest -q sympy/core/tests/test_numbers.py` | 3.63 s |
| `add.py`, `mul.py` | `Add`, `Mul` and their `flatten` rules | `python -m pytest -q sympy/core/tests/test_arit.py` | 3.26 s |
| `power.py` | `Pow` | `python -m pytest -q sympy/core/tests/test_power.py` | 1.88 s |
| `symbol.py` | `Symbol`, `Dummy`, `Wild`, `symbols()` | `python -m pytest -q sympy/core/tests/test_symbol.py` | 0.44 s |
| `sympify.py` | `sympify()`: Python objects to SymPy objects | `python -m pytest -q sympy/core/tests/test_sympify.py` | 0.73 s |
| `relational.py` | `Relational`, `Eq`, `Ne`, `Lt`, `Le`, `Gt`, `Ge` | `python -m pytest -q sympy/core/tests/test_relational.py` | 4.11 s |
| `function.py` | `Function`, `AppliedUndef`, `Derivative`, `Lambda`, `diff` | `python -m pytest -q sympy/core/tests/test_function.py` | 5.84 s |
| `assumptions.py`, `facts.py` | assumption queries and rule-based deduction | `python -m pytest -q sympy/core/tests/test_assumptions.py`; `python -m pytest -q sympy/core/tests/test_facts.py` | 1.28 s; 0.19 s |
| `evalf.py` | numerical evaluation (`N`, `evalf`) via mpmath | `python -m pytest -q sympy/core/tests/test_evalf.py` | 3.45 s |
| `cache.py` | `cacheit`, `clear_cache`, `print_cache` | `python -m pytest -q sympy/core/tests/test_cache.py` | 0.18 s |
| `singleton.py` | `Singleton` metaclass and registry `S` | `python -m pytest -q sympy/core/tests/test_singleton.py` | 0.19 s |
| `parameters.py` | thread-local `global_parameters`, `evaluate` context manager | `python -m pytest -q sympy/core/tests/test_parameters.py` | 0.33 s |
| `containers.py` | `Tuple`, `Dict` | `python -m pytest -q sympy/core/tests/test_containers.py` | 0.37 s |

Conventions and traps (each points at the code it comes from):

- Read children with `.args`, never `._args`; `_args` is only set in `__new__` (`basic.py:1024-1030`). The rule `x == x.func(*x.args)` must hold (`basic.py:974`).
- `Basic.__new__` stores `obj._args = args`, so every argument must be a `Basic` (`basic.py:296-301`).
- `==` is structural: `Basic.__eq__` compares `_hashable_content()` (`basic.py:521`). For mathematical equality use `Expr.equals` (`expr.py:786`). Overriding `__eq__` also needs `_hashable_content` (`basic.py:355-362`).
- Symbols are cached by name and assumptions, so `Symbol('x', real=True) != Symbol('x')` (`symbol.py:403-428`). `Dummy` is never cached (`symbol.py:377`).
- `@cacheit` functions must return immutable values (`cache.py:53-70`). Cache size comes from `SYMPY_CACHE_SIZE` (`cache.py:138-160`).
- Singleton classes (`metaclass=Singleton`) return one instance; reach them through `S` (`singleton.py:222`).
- `global_parameters` is thread-local but the cache is not (`parameters.py` docstring). Use `with evaluate(False):` to build unevaluated trees (`parameters.py:71`).
- `sympify` keeps Python floats as `Float` unless `rational=True` (`sympify.py:382`).
- Import randomness from `sympy.core.random`, not the stdlib `random` (`random.py` docstring).
- Do not hand-edit `assumptions_generated.py`; run `bin/ask_update.py` (`assumptions.py:244`).
- `intfunc.py` holds helpers split out of `numbers`/`power` to avoid import cycles (`intfunc.py` docstring).
- A `Relational` simplification must keep its truth value (`relational.py` docstring).
