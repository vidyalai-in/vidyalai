# sympy/polys notes

Polynomial algorithms and algebraic objects: `Poly` and the public polynomial API, sparse and dense polynomial rings and fields, factorization, GCD, square-free, root isolation, Groebner bases, and `domains/`. Run pytest from the repo root (the root `conftest.py` applies). Times are wall-clock for one run here.

| Module | Holds | Command | Time |
|---|---|---|---|
| `polytools.py` | `Poly` class, public API (`gcd`, `factor_list`, `sqf_list`) | `python -m pytest -q sympy/polys/tests/test_polytools.py` | 15.2 s |
| `rings.py` | sparse `PolyRing`, `PolyElement`, `ring()` | `python -m pytest -q sympy/polys/tests/test_rings.py` | 4.9 s |
| `fields.py` | sparse `FracField`, `field()` | `python -m pytest -q sympy/polys/tests/test_fields.py` | 4.6 s |
| `polyclasses.py` | OO wrappers `DMP`, `DMF`, `ANP` over dense lists | `python -m pytest -q sympy/polys/tests/test_polyclasses.py` | 4.5 s |
| `densebasic.py` | dense list helpers: degree, LC, strip | `python -m pytest -q sympy/polys/tests/test_densebasic.py` | 4.7 s |
| `densearith.py` | dense arithmetic | `python -m pytest -q sympy/polys/tests/test_densearith.py` | 6.1 s |
| `densetools.py` | advanced dense tools | `python -m pytest -q sympy/polys/tests/test_densetools.py` | 4.8 s |
| `factortools.py` | factorization in characteristic zero | `python -m pytest -q sympy/polys/tests/test_factortools.py` | 5.9 s |
| `sqfreetools.py` | square-free decomposition | `python -m pytest -q sympy/polys/tests/test_sqfreetools.py` | 4.5 s |
| `euclidtools.py` | GCDs, LCMs, remainder sequences | `python -m pytest -q sympy/polys/tests/test_euclidtools.py` | 6.0 s |
| `rootisolation.py` | real and complex root isolation | `python -m pytest -q sympy/polys/tests/test_rootisolation.py` | 5.4 s |
| `rootoftools.py` | `RootOf` class | `python -m pytest -q sympy/polys/tests/test_rootoftools.py` | 6.8 s |
| `galoistools.py` | univariate polys over finite fields | `python -m pytest -q sympy/polys/tests/test_galoistools.py` | 5.0 s |
| `groebnertools.py` | Groebner bases | `python -m pytest -q sympy/polys/tests/test_groebnertools.py` | 4.8 s |
| `polyoptions.py` | `Options`, `build_options()` | `python -m pytest -q sympy/polys/tests/test_polyoptions.py` | 3.0 s |
| `polyutils.py` | helpers for the high-level classes | `python -m pytest -q sympy/polys/tests/test_polyutils.py` | 4.2 s |
| `constructor.py` | builds a domain from expressions | `python -m pytest -q sympy/polys/tests/test_constructor.py` | 4.2 s |
| `monomials.py` | monomial tools | `python -m pytest -q sympy/polys/tests/test_monomials.py` | 3.1 s |
| `orderings.py` | monomial orders | `python -m pytest -q sympy/polys/tests/test_orderings.py` | 2.9 s |
| `domains/` | domain classes (ZZ, QQ, GF, ...) | `python -m pytest -q sympy/polys/domains/tests/test_domains.py` | 8.1 s |

## Conventions and traps

- Dense polynomials are plain lists, highest degree first. Zero is `[]`, and `dup_degree([])` is `-1` (`densebasic.py`).
- `dup_*` functions are univariate. `dmp_*` functions take `u`, the number of levels below the ground domain (`dmp_degree(f, u)`). Dense helpers take the domain `K` explicitly, e.g. `dup_LC(f, K)`.
- `Poly.rep` is a dense `DMP`. `ring()` returns sparse `PolyElement`s. Do not mix them; convert with `Poly.to_ring()`.
- Public functions are added to `__all__` by the `@public` decorator (`sympy/utilities/decorator.py`), not by hand.
- `Poly` binary operators go through `_polifyit` (`polytools.py`). Expression operands are converted with `from_expr`; non-polynomial expressions fall back to the expression method with a deprecation warning.
- `build_options(gens, args)` treats a single argument as the options dict, so `build_options({'domain': 'ZZ'})` works (`polyoptions.py`).
- `polyconfig.using(**kwargs)` restores switches to their defaults, not to their previous values, and has no `try/finally` (`polyconfig.py`). Save and reset values yourself if you need them back.
- Switches are read from `SYMPY_<KEY>` environment variables at import (`configure()`). `query()` returns `None` for unknown keys.
- ZZ and QQ pick python or gmpy implementations based on `GROUND_TYPES` (`domains/__init__.py`, `domains/groundtypes.py`).
- Tests marked `@tooslow` are skipped (`sympy/testing/pytest.py`).
