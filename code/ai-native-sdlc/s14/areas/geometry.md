# sympy/geometry — notes for agents

Euclidean geometry objects (points, lines, planes, polygons, conics, curves) built on SymPy expressions and sets.

## Modules
- `entity.py`: `GeometryEntity` base class and `GeometrySet` (also a `sympy.sets.Set`); `translate`/`scale`/`rotate` helpers.
- `point.py`: `Point` (n-dim), `Point2D`, `Point3D`; dimension normalization.
- `line.py`: `LinearEntity`, `Line`, `Ray`, `Segment`, plus 2D and 3D variants.
- `plane.py`: `Plane`.
- `polygon.py`: `Polygon`, `RegularPolygon`, `Triangle`; `rad`, `deg`.
- `ellipse.py`: `Ellipse`, `Circle` (a subclass of `Ellipse`).
- `curve.py`: `Curve`, a parametric curve `(x(t), y(t))`.
- `parabola.py`: `Parabola`.
- `util.py`: free functions such as `intersection`, `closest_points`, `convex_hull`, `centroid`, `are_similar`, `idiff`.
- `exceptions.py`: `GeometryError(ValueError)`.
- `__init__.py`: public names in `__all__`.

## Tests (one file per module; run only the one you changed)
Command: `python -m pytest -q sympy/geometry/tests/<file>`
- `test_point.py`: 13 passed, about 3.8 s wall.
- `test_line.py`: 41 passed, about 8.1 s.
- `test_polygon.py`: 24 passed, 1 deselected, about 8.4 s.
- `test_ellipse.py`: 18 passed, 2 deselected, about 5.0 s.
- `test_plane.py`: 6 passed, about 4.4 s.
- `test_curve.py`: 6 passed, 1 deselected, about 3.4 s.
- `test_parabola.py`: 2 passed, about 3.5 s.
- `test_util.py`: 7 passed, about 3.8 s.
- `test_entity.py`: 6 passed, about 6.1 s.
- `test_geometrysets.py`: 1 passed, about 3.0 s (set operations on geometry objects).
Times are wall-clock from one run each. I did not look into why some runs report deselected tests.

## Conventions and traps (from the code)
- Floats passed to `Point` become exact Rationals (`nsimplify(..., rational=True)`) unless `evaluate=False` (`point.py`, `Point.__new__`).
- `Point.__eq__` returns False for anything that is not a `Point`; it does not sympify, so `Point(0, 0) == (0, 0)` is False (`point.py`, `__eq__`).
- Two coordinates give `Point2D`, three give `Point3D`. Use `dim=` to pad, and `Point._normalize_dimension` to bring several points to one dimension.
- Coordinate arithmetic (`__add__`, `__mul__`, and similar) calls `simplify` on the result, so outputs are simplified, not raw.
- `LinearEntity.__new__` raises ValueError when the two points are equal; its comment says subclasses may return a single point instead.
- `Triangle` takes three points, or one of the keywords `sss=`, `asa=`, `sas=`; any other input raises `GeometryError` (`polygon.py`, `Triangle.__new__`).
- Per the `entity.py` docstring, points are the only `GeometryEntity` not considered a `Set`.
- Set operations on geometry objects dispatch through `union_sets` and `intersection_sets` in `entity.py`.
