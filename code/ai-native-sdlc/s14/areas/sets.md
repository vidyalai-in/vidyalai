# sympy/sets: notes for agents

Purpose: symbolic sets (intervals, finite sets, unions, number sets, image and condition sets) and their membership and subset logic.

## Main modules
- `sets.py`: `Set` base class; `Interval`, `FiniteSet`, `Union`, `Intersection`, `Complement`, `SymmetricDifference`, `ProductSet`, `DisjointUnion`, `EmptySet`, `UniversalSet`; `imageset()`; `simplify_union`/`simplify_intersection`; `SetKind`.
- `fancysets.py`: `Naturals`, `Naturals0`, `Integers`, `Rationals`, `Reals`, `Complexes`; `ImageSet`, `Range`, `ComplexRegion` (Cartesian and Polar).
- `contains.py`: `Contains(x, S)`, the boolean membership expression.
- `conditionset.py`: `ConditionSet`, the set `{x | condition}` filtered from a base set.
- `ordinals.py`: `Ordinal`, `OmegaPower`, `ord0`.
- `powerset.py`: `PowerSet`.
- `setexpr.py`: `SetExpr`, an Expr wrapper for set-valued arithmetic.
- `handlers/`: multipledispatch rules for union, intersection, subset, comparison and set arithmetic. No test file imports them directly; they are exercised through the tests below.

## Tests (run only the file for the module you change; never the whole suite)
Timings are wall-clock on this machine, from reruns after one transient sandbox error.
- `sets.py`: `python -m pytest -q sympy/sets/tests/test_sets.py` (116 passed, 5 xfailed, 7.2 s)
- `fancysets.py`: `python -m pytest -q sympy/sets/tests/test_fancysets.py` (54 passed, 2 xfailed, 7.8 s)
- `contains.py`: `python -m pytest -q sympy/sets/tests/test_contains.py` (6 passed, 3.0 s)
- `conditionset.py`: `python -m pytest -q sympy/sets/tests/test_conditionset.py` (15 passed, 3.5 s)
- `ordinals.py`, `powerset.py`, `setexpr.py`: each has `tests/test_<module>.py`. Run together: `python -m pytest -q sympy/sets/tests/test_ordinals.py sympy/sets/tests/test_powerset.py sympy/sets/tests/test_setexpr.py` (42 passed, 3.8 s)

## Conventions and traps
- Subclasses implement `_contains`, not `contains`. Return `None` when unknown so the result stays an unevaluated `Contains` (sets.py:401-429; contains.py:51-63).
- `x in S` raises `TypeError` unless the answer is a plain bool. For symbolic `x`, use `S.contains(x)` (sets.py:851-859, 353-399).
- `Interval(a, b)` may return something else: `EmptySet` if `b < a`, `FiniteSet(a)` if `a == b` and closed. Infinite endpoints are forced open. Non-real endpoints raise `ValueError` (sets.py:1105-1129).
- `EmptySet`, `UniversalSet`, and the fancysets number sets are singletons. Compare with `is` or use the `S.<Name>` accessor (sets.py:1858, 1932; fancysets.py:27, 76, 169, 242, 1512).
- Subclass chains: `Naturals0` extends `Naturals`, `Reals` extends `Interval`, `Complexes` extends `CartesianComplexRegion`, so `isinstance` checks match them too (fancysets.py:142, 242, 1512).
- `Set._eval_is_subset` defaults to `None` (unknown), not `False`. `is_subset` can return `None` (sets.py:431-475).
- `FiniteSet` sorts and deduplicates its args, including with `evaluate=False` (sets.py:2021-2046).
- `sets.py` imports `handlers/` modules inside function bodies to avoid import cycles (e.g. sets.py:2613, 2704, 2770-2795). `__init__.py:12` imports `handlers.comparison` for its `_eval_is_eq` registrations; keep that import.
