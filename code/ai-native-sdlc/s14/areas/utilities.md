# sympy/utilities — notes for agents

General-purpose helpers shared across SymPy: iterable tools, misc helpers, decorators, warnings, lambdify and code generation.

## Main modules
- `iterables.py` — sequence, partition, permutation and set helpers (flatten, sift, group, uniq, partitions, subsets, topological_sort, iterable, default_sort_key, ordered).
- `misc.py` — filldedent, strlines/rawlines, as_int, func_name, translate/replace, Undecidable, find_executable.
- `exceptions.py` — SymPyDeprecationWarning, sympy_deprecation_warning, ignore_warnings.
- `decorator.py` — threaded/xthreaded, public, deprecated, memoize_property, doctest_depends_on.
- `lambdify.py` — lambdify (SymPy expression to Python callable), implemented_function, lambdastr.
- `codegen.py` — C, Fortran, Julia, Octave and Rust routine generation (codegen, make_routine). Its docstring says it is work in progress.
- `autowrap.py` — compiles generated code and wraps it (autowrap, ufuncify) via f2py/Cython backends.
- `_compilation/` — compile and link helpers used by autowrap.
- `enumerative.py` — multiset partition enumeration; re-exported from iterables.py.
- `matchpy_connector.py` — optional MatchPy pattern matching on SymPy expressions.
- `timeutils.py` (timed, timethis), `source.py` (get_class, get_mod_func).
- `memoization.py`, `magic.py`, `pkgdata.py` — no test file in tests/; pkgdata is deprecated.
- `randtest.py`, `tmpfiles.py`, `pytest.py`, `runtests.py` — deprecated shims.

## Tests (one file at a time; never the full suite)
Times are pytest's reported run time on this checkout.
- iterables.py: `python -m pytest -q sympy/utilities/tests/test_iterables.py` — 49 passed, 0.68s
- misc.py: `python -m pytest -q sympy/utilities/tests/test_misc.py` — 11 passed, 2.33s
- exceptions.py, decorator.py, timeutils.py, source.py: `python -m pytest -q sympy/utilities/tests/test_exceptions.py sympy/utilities/tests/test_decorator.py sympy/utilities/tests/test_timeutils.py sympy/utilities/tests/test_source.py` — 9 passed, 0.36s
- enumerative.py, matchpy_connector.py: `python -m pytest -q sympy/utilities/tests/test_enumerative.py sympy/utilities/tests/test_matchpy_connector.py` — 5 passed, 3 skipped, 0.32s
- lambdify.py: `python -m pytest -q sympy/utilities/tests/test_lambdify.py` — 120 passed, 44 skipped, 2.19s
- codegen.py, autowrap.py: `python -m pytest -q sympy/utilities/tests/test_codegen.py sympy/utilities/tests/test_autowrap.py` — 70 passed, 0.75s
- _compilation/: `python -m pytest -q sympy/utilities/_compilation/tests/test_compilation.py` — 1 skipped, 1 deselected, 0.10s

Skips were not investigated.

## Conventions and traps
- `randtest`, `tmpfiles`, `pytest` and `runtests` emit a deprecation warning on import. Import the replacements instead: `sympy.core.random`, `sympy.testing.tmpfiles`, `sympy.testing.pytest`, `sympy.testing.runtests`.
- `sympy_deprecation_warning` takes `deprecated_since_version` and `active_deprecations_target`; the target must not contain `(`, `)` or `=` (exceptions.py:73-74). `deprecated` (decorator.py:253) takes the same two as keyword-only arguments.
- `iterable()` treats str, dict and NotIterable as non-iterable by default. Pass `exclude=None` for plain Python semantics. A class can set `_iterable` to override the check (iterables.py:3109).
- `@public` must be the outermost decorator, because it writes to the decorated object's module namespace (decorator.py:186).
- `sympy/utilities/__init__.py` re-exports only the names in its `__all__`; import other helpers from their submodule.
- `filldedent` returns a string that starts with a newline (misc.py:22-38).
- `cartes` in iterables.py is a backwards-compatible alias of `itertools.product`.
