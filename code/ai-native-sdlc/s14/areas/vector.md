# sympy/vector — notes for agents

3-D vector calculus on SymPy expressions: coordinate systems, vectors, dyadics, differential operators, and integrals over regions.

## Main modules
- `coordsysrect.py` — `CoordSys3D`: coordinate systems, `locate_new`, `orient_new_*`.
- `vector.py` — `Vector`, `BaseVector`, `VectorAdd/Mul/Zero`, `Cross`, `Dot`; singleton `Vector.zero`.
- `dyadic.py` — `Dyadic` and its classes (outer products `a | b`); `basisdependent.py` is their shared base.
- `functions.py` — `express`, `laplacian`, `is_conservative`, `is_solenoidal`, `scalar_potential`, `directional_derivative`.
- `operators.py` — `gradient`, `divergence`, `curl`, `Laplacian` and their unevaluated classes.
- `deloperator.py` — `Del` (nabla): `delop(f)`, `delop & v`, `delop ^ v`.
- `point.py` — `Point`: positions relative to a parent point.
- `orienters.py` — Axis/Body/Space/Quaternion orienters used by `CoordSys3D.orient_new`.
- `scalar.py` — `BaseScalar`, the coordinate variables (`N.x`).
- `kind.py` — `VectorKind`; registers a `Mul` kind rule on import.
- `integrals.py` — `ParametricIntegral`, `vector_integrate`; uses `parametricregion.py` and `implicitregion.py`.

## Tests (run from repo root; time is pytest's reported time, all passed)
| Module(s) | Test file | Command | Result |
|---|---|---|---|
| coordsysrect, point, orienters | test_coordsysrect.py | `python -m pytest -q sympy/vector/tests/test_coordsysrect.py` | 29 passed, 5.58s |
| vector, kind | test_vector.py | `python -m pytest -q sympy/vector/tests/test_vector.py` | 23 passed, 1 xfailed, 0.80s |
| dyadic | test_dyadic.py | `python -m pytest -q sympy/vector/tests/test_dyadic.py` | 3 passed, 0.54s |
| functions | test_functions.py | `python -m pytest -q sympy/vector/tests/test_functions.py` | 17 passed, 4.10s |
| functions, deloperator | test_field_functions.py | `python -m pytest -q sympy/vector/tests/test_field_functions.py` | 26 passed, 2.84s |
| operators | test_operators.py | `python -m pytest -q sympy/vector/tests/test_operators.py` | 6 passed, 0.26s |
| integrals | test_integrals.py | `python -m pytest -q sympy/vector/tests/test_integrals.py` | 4 passed, 2.13s |
| implicitregion | test_implicitregion.py | `python -m pytest -q sympy/vector/tests/test_implicitregion.py` | 4 passed, 1.28s |
| parametricregion | test_parametricregion.py | `python -m pytest -q sympy/vector/tests/test_parametricregion.py` | 2 passed, 0.55s |
| printing | test_printing.py | `python -m pytest -q sympy/vector/tests/test_printing.py` | 7 passed, 1 xfailed, 0.67s |

## Conventions and traps
- The zero vector is the singleton `Vector.zero`. `Vector.zero == 0` is False (`basisdependent.py`, `BasisDependentZero.__eq__`), so compare against `Vector.zero`. `express` accepts both (`functions.py`, first lines).
- `&` is dot and `^` is cross on vectors and on `Del`. `a | b` builds a `Dyadic` (`vector.py`, `__or__`).
- Defaults differ: `gradient`, `divergence` and `curl` in `operators.py` default to `doit=True`, but the `Del` methods in `deloperator.py` default to `doit=False`, so `delop(f)` returns unevaluated `Derivative`s until you call `.doit()`.
- `CoordSys3D` names are strings and become prefixes in output (`N.i`, `N.x`). Default base-vector names are `i, j, k`. Default variable names depend on the transformation: cartesian `x, y, z`; spherical `r, theta, phi`; cylindrical `r, theta, z` (`coordsysrect.py`, around line 168).
- `express(expr, B)` re-expresses only base vectors. Pass `variables=True` to also rewrite another system's base scalars (`functions.py`, lines 76–82).
- `Point.locate_new(name, pos)` takes `pos` relative to the calling point. `p.position_wrt(other)` gives where `p` sits as seen from `other` (docstring example: `N.origin.position_wrt(p1)` is `(-10)*N.i` when `p1` is at `10*N.i`).
- `Point.position_wrt` and `CoordSys3D.position_wrt` are `@cacheit`. Build objects through the public constructors and methods; `Basic` args are what identify them.
- Printing hooks live on the objects: `BaseVector` sets `_pretty_form` and `_latex_form` (`vector.py`, around line 467); `_sympystr` is defined on `Del`, `Point`, and the vector classes.
