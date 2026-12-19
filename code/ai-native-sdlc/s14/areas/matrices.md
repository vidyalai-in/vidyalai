# sympy/matrices notes

Dense and sparse matrix classes, matrix algorithms, and the symbolic `MatrixExpr` classes (in `expressions/`).

## Modules, tests, timings

Run from the repo root. Times are wall-clock for one test file on this WSL machine, including pytest start-up. Never run the whole suite.

| Module | Holds | Test command | Time |
|---|---|---|---|
| `matrixbase.py` | `MatrixBase`: shared API, indexing, arithmetic | `python -m pytest -q sympy/matrices/tests/test_matrixbase.py` | 23 s |
| `repmatrix.py` | `RepMatrix`: storage in a `DomainMatrix` (`_rep`) | `python -m pytest -q sympy/matrices/tests/test_repmatrix.py` | 4 s |
| `dense.py` | `DenseMatrix`, `MutableDenseMatrix`, `zeros`, `eye`, `diag` | `python -m pytest -q sympy/matrices/tests/test_matrices.py` | 17 s |
| `sparse.py` | `SparseRepMatrix`, `MutableSparseMatrix` | `python -m pytest -q sympy/matrices/tests/test_sparse.py` | 3 s |
| `immutable.py` | `ImmutableDenseMatrix`, `ImmutableSparseMatrix` | `python -m pytest -q sympy/matrices/tests/test_immutable.py` | 3 s |
| `common.py` | deprecated mixins (`MatrixCommon`) | `python -m pytest -q sympy/matrices/tests/test_commonmatrix.py` | 4 s |
| `matrices.py` | deprecated classes (shares `test_matrices.py`) | `python -m pytest -q sympy/matrices/tests/test_matrices.py` | 17 s |
| `determinant.py` | `det` and its algorithms | `python -m pytest -q sympy/matrices/tests/test_determinant.py` | 8 s |
| `eigen.py` | eigenvalues, eigenvectors, diagonalization, definiteness | `python -m pytest -q sympy/matrices/tests/test_eigen.py` | 9 s |
| `solvers.py` | `solve`, least squares, triangular and Gauss-Jordan solves | `python -m pytest -q sympy/matrices/tests/test_solvers.py` | 4 s |
| `decompositions.py` | LU, QR, Cholesky, LDL, SVD | `python -m pytest -q sympy/matrices/tests/test_decompositions.py` | 4 s |
| `expressions/matexpr.py` | `MatrixExpr` base class | `python -m pytest -q sympy/matrices/expressions/tests/test_matexpr.py` | 4 s |
| `reductions.py`, `subspaces.py`, `normalforms.py`, `graph.py`, `sparsetools.py` | rref/rank, nullspace, Smith/Hermite forms, components, dok/csr | `test_reductions.py`, `test_subspaces.py`, `test_normalforms.py`, `test_graph.py`, `test_sparsetools.py` | not timed |
| `inverse.py`, `utilities.py`, `kind.py` | `inv`/pseudoinverse; `dotprodsimp`, `_iszero`; `MatrixKind` | no dedicated test file in `tests/` | - |

## Conventions and traps

- Aliases in `__init__.py`: `Matrix` = `MutableDenseMatrix`, `SparseMatrix` = `MutableSparseMatrix`, `ImmutableMatrix` = `ImmutableDenseMatrix`.
- Mutable matrices are unhashable (`Matrix.__hash__` is `None`). `ImmutableRepMatrix.__hash__` uses only `(class, shape)` (`immutable.py:48`), so equal-shape matrices collide; `==` still compares content.
- `RepMatrix` storage uses only the ZZ, QQ or EXRAW domains, not `QQ[x]`, because those differ from `Expr` behaviour (`repmatrix.py:53-61`).
- Private `_mat` and `_smat` emit deprecation warnings (`dense.py:51`, `sparse.py:240`). Use the public API.
- `common.py` and `matrices.py` are deprecated; `matrices.py` says not to add code there. Subclassing a mixin warns (`common.py:148`).
- `_iszero(x)` returns `x.is_zero`, so `None` means unknown, not zero (`utilities.py:70`). Test with `is True`, not truthiness.
- `dotprodsimp` state is thread-local (`utilities.py:15-19`). In `_get_intermediate_simp`, a `False` from the per-call argument or the global state selects the off path (`utilities.py:55-61`).
- `ShapeError` subclasses both `ValueError` and `MatrixError` (`exceptions.py`).
- `MatrixExpr` equality (`expressions/matexpr.py:477-486`) is `False` on shape mismatch or non-matrix operands, and `True` only when `(lhs - rhs).is_ZeroMatrix`.
