# sympy/tensor — agent notes

Symbolic index notation (`Indexed`, abstract tensors with contraction) and N-dimensional arrays (`Array`, unevaluated array expressions).

## Main modules
- `tensor.py` — abstract tensors: `TensorIndexType`, `TensorIndex`, `TensorHead`/`tensorhead`, `Tensor`, `TensAdd`, `TensMul`, `TensorElement`, canonicalization via `canon_bp`.
- `indexed.py` — `IndexedBase`, `Indexed`, `Idx` for components such as `M[i, j]`.
- `index_methods.py` — `get_indices`, `get_contraction_structure`: free and repeated index analysis.
- `functions.py` — `TensorProduct` and `shape`.
- `toperators.py` — `PartialDerivative` for tensor expressions.
- `array/ndim_array.py` — base `NDimArray` and `ArrayKind`; `dense_ndim_array.py` / `sparse_ndim_array.py` hold the concrete classes.
- `array/arrayop.py` — `tensorproduct`, `tensorcontraction`, `tensordiagonal`, `permutedims`, `derive_by_array`; `array/array_comprehension.py` — `ArrayComprehension`.
- `array/expressions/` — unevaluated `ArrayTensorProduct`, `ArrayContraction`, etc. in `array_expressions.py`; `simplification.py`; `from_*` modules convert to and from matrix and indexed forms.

## Tests (one run each; wall time includes ~2.5 s sympy import)
Run only the file for what you change (tests sit in `tests/` beside the code).
- `tensor.py`: `python -m pytest -q sympy/tensor/tests/test_tensor.py` — 71 passed, 1 xfailed, 9.0 s
- `tensor.py` (`TensorElement`): `python -m pytest -q sympy/tensor/tests/test_tensor_element.py` — 1 passed, 3.0 s
- `indexed.py`: `python -m pytest -q sympy/tensor/tests/test_indexed.py` — 31 passed, 4.1 s
- `index_methods.py`: `python -m pytest -q sympy/tensor/tests/test_index_methods.py` — 15 passed, 2.9 s
- `functions.py`: `python -m pytest -q sympy/tensor/tests/test_functions.py` — 3 passed, 2.8 s
- `toperators.py`: `python -m pytest -q sympy/tensor/tests/test_tensor_operators.py` — 14 passed, 3.3 s
- `array/ndim_array.py` and dense/sparse: `python -m pytest -q sympy/tensor/array/tests/test_ndim_array.py` — 7 passed, 3.2 s
- `array/arrayop.py`: `python -m pytest -q sympy/tensor/array/tests/test_arrayop.py` — 9 passed, 3.4 s
- `array/expressions/`: `python -m pytest -q sympy/tensor/array/expressions/tests/test_array_expressions.py` — 45 passed, 3.3 s

## Conventions and traps (as the code does them)
- `is_up=True` means contravariant and is the default; a covariant index is written `-a` (`tensor.py` module docstring, `TensorIndex` docs).
- Repeated indices in a product are summed (Einstein convention); dummy indices have no names internally.
- Calling a tensor, `t(a, b)`, is deprecated (`deprecate_call`, `tensor.py:91`); use `substitute_indices` (`tensor.py:5283`). `fun_eval` is deprecated the same way.
- `TensorIndexType` keywords `dummy_fmt` and `metric`, plus `data`, `get_kronecker_delta()` and `get_epsilon()`, are deprecated (`tensor.py:1047-1237`); array data goes through `replace_with_arrays()`.
- `Idx(n)` with an integer returns that number, not an `Idx`; `Idx('i')` makes an integer `Symbol` (`indexed.py:645-660`).
- `IndexedBase(label)` given a matrix or `NDimArray` returns that object unchanged (`indexed.py:447-448`).
- Without `shape`, an `IndexedBase` is assumed as large as its index ranges (`indexed.py` module docstring); give `shape` for component conversion.
- `Array` is an alias of `ImmutableDenseNDimArray` (`array/__init__.py:258`). Mutable and sparse variants also exist.
- `rank()` is deprecated in favour of `ndim` (`array/ndim_array.py:297`).
- Axes arguments to `tensorcontraction` and `tensordiagonal` are 0-based (`array/__init__.py` docstring); `tensorcontraction` sums over the axes, `tensordiagonal` does not.
- `array/expressions/conv_*` modules are deprecated aliases of the `from_*` modules (`conv_array_to_indexed.py:6-9`); new code imports `from_*`.
- Check array kind with `isinstance(x.kind, ArrayKind)`; compare the element kind with `is` (`ndim_array.py` docstring).
- Canonicalization uses the Butler–Portugal algorithm, `canon_bp` (`tensor.py:5037`).
