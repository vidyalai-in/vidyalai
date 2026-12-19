# sympy/plotting

Plots SymPy expressions (2D/3D curves, surfaces, contours, implicit regions) through a pluggable backend.

## Main modules
- `plot.py`: public API (`plot`, `plot_parametric`, `plot3d`, `plot3d_parametric_line/surface`, `plot_contour`) and `plot_factory` / `plot_backends` dispatch.
- `series.py`: data series classes (`BaseSeries` and subclasses such as `LineOver1DRangeSeries`, `SurfaceOver2DRangeSeries`, `ImplicitSeries`) that compute points and meshes.
- `plot_implicit.py`: `plot_implicit` for implicit relations and boolean combinations.
- `plotgrid.py`: `PlotGrid`, which lays several existing plots out in one figure.
- `backends/`: `base_backend.py` (`Plot` base class, `_show` flag), `matplotlibbackend/`, `textbackend/`.
- `textplot.py`: ASCII plotting (`textplot`). `utils.py`: argument unpacking and range handling for the plot functions.
- `experimental_lambdify.py`: a self-contained lambdify rewrite. Only its tests import it.
- `intervalmath/`: interval arithmetic used by `series.py` and `plot_implicit`.
- `pygletplot/`: legacy 3D OpenGL viewer (`PygletPlot`), needs `pyglet`.

## Tests and commands
Run only the file for what you changed. Wall times are from this environment, including ~2.5 s of pytest startup.
- `plot.py`, `plotgrid.py`, `backends/`: `python -m pytest -q sympy/plotting/tests/test_plot.py` (3.3 s)
- `series.py`: `python -m pytest -q sympy/plotting/tests/test_series.py` (5.5 s)
- `plot_implicit.py`: `python -m pytest -q sympy/plotting/tests/test_plot_implicit.py` (2.8 s)
- `textplot.py`: `python -m pytest -q sympy/plotting/tests/test_textplot.py` (3.1 s)
- `utils.py`: `python -m pytest -q sympy/plotting/tests/test_utils.py` (3.4 s)
- `experimental_lambdify.py`: `python -m pytest -q sympy/plotting/tests/test_experimental_lambdify.py` (2.7 s)
- `intervalmath/`: `python -m pytest -q sympy/plotting/intervalmath/tests/` (test_intervalmath.py alone: 2.9 s)
- `pygletplot/`: `python -m pytest -q sympy/plotting/pygletplot/tests/test_plotting.py` (2.7 s)
- Here matplotlib and pyglet are not installed, so most matplotlib and all pyglet tests skip. The skips are not passes.

## Conventions and traps
- Pick a backend with `backend=`: a string key of `plot_backends` (`'matplotlib'`, `'text'`) or a `Plot` subclass. With the default, `plot_factory` falls back to `TextBackend` if matplotlib cannot be imported.
- `show=True` is the default. `base_backend._show` is a module-level flag, and `unset_show()` sets it to False for the whole process. `test_plot.py` calls it at import time.
- Sampling is set with `n`, or `n1`/`n2` for two-direction series. `_set_discretization_points` in `series.py` maps the legacy `nb_of_points*` and `points` keywords onto these.
- `ImplicitSeries` forces `adaptive=True` for `BooleanFunction` and `Ne` expressions and emits a warning.
- Numerical evaluation in `series.py` uses `sympy.utilities.lambdify`, not `experimental_lambdify`.
- `plot_implicit` defaults to `adaptive=True`. The `plot` docstring says its `adaptive` default is False.
- Tests that save images write into `TemporaryDirectory`. `tests/test_region_*.png` are reference images for `test_plot_implicit.py`.
