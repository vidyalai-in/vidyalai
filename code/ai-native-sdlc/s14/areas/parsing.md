# sympy/parsing — agent notes

Purpose: turn text (Python-like strings, LaTeX, Mathematica, Maxima, SMT-LIB, C, Fortran, Autolev) into SymPy objects or code.

## Main modules and their tests
Timings are pytest's report from this checkout (wall clock ~3 s more per run). "skipped here": antlr4, lark, lfortran and clang are not installed in this checkout, so those tests did not run.
- `sympy_parser.py`: `parse_expr`, token transformations, `standard_transformations`, `T[...]`.
  `python -m pytest -q sympy/parsing/tests/test_sympy_parser.py` (30 passed, 0.59 s)
  `python -m pytest -q sympy/parsing/tests/test_implicit_multiplication_application.py` (6 passed, 0.29 s)
- `ast_parser.py`: older `parse_expr(s, local_dict)`, AST-based number wrapping.
  `python -m pytest -q sympy/parsing/tests/test_ast_parser.py` (1 passed, 0.25 s)
- `mathematica.py`: `parse_mathematica`; `mathematica()` is deprecated.
  `python -m pytest -q sympy/parsing/tests/test_mathematica.py` (17 passed, 4.18 s)
- `maxima.py`: `parse_maxima`, string rewriting into SymPy syntax.
  `python -m pytest -q sympy/parsing/tests/test_maxima.py` (3 passed, 0.25 s)
- `sym_expr.py`: `SymPyExpression`, wrapper for C/Fortran conversion.
  `python -m pytest -q sympy/parsing/tests/test_sym_expr.py` (1 passed, 0.12 s)
- `c/c_parser.py`: `parse_c` (needs clang).
  `python -m pytest -q sympy/parsing/tests/test_c_parser.py` (1 passed, 1.57 s)
- `fortran/fortran_parser.py`: `src_to_sympy` (needs lfortran).
  `python -m pytest -q sympy/parsing/tests/test_fortran_parser.py` (1 passed, 0.27 s)
- `latex/__init__.py`: `parse_latex(s, strict=False, backend="antlr")`. ANTLR code: `_parse_latex_antlr.py`, `_antlr/`. Lark code: `lark/`, grammar in `lark/grammar/*.lark`.
  `python -m pytest -q sympy/parsing/tests/test_latex.py` (ANTLR; skipped here)
  `python -m pytest -q sympy/parsing/tests/test_latex_lark.py` (skipped here)
  `python -m pytest -q sympy/parsing/tests/test_custom_latex.py` (skipped here)
  `python -m pytest -q sympy/parsing/tests/test_latex_deps.py` (1 passed, 0.45 s)
- `autolev/`: `parse_autolev(code)` returns generated code text, not an expression (ANTLR).
  `python -m pytest -q sympy/parsing/tests/test_autolev.py` (skipped here)
- `smtlib/`: `parse_smtlib` (Lark).
  `python -m pytest -q sympy/parsing/tests/test_smtlib_parser.py` (skipped here)
## Conventions and traps
- Do not edit `latex/_antlr/*.py` or `autolev/_antlr/*.py` ("GENERATED ... DO NOT EDIT"). Edit `LaTeX.g4` or `Autolev.g4`, then run `python -m sympy.parsing.latex._build_latex_antlr` or `python -m sympy.parsing.autolev._build_autolev_antlr` (needs the `antlr4` tool on PATH).
- `sympy_parser.parse_expr` calls `eval`; its docstring warns against unsanitized input.
- Default `global_dict` is `from sympy import *` plus builtins, with `max`/`min` mapped to `Max`/`Min`.
- Default `transformations` is `standard_transformations` (5 steps). `2x` needs `implicit_multiplication_application` or `transformations='implicit'` (first 6); `'all'` uses every step.
- `evaluate=False` works by rewriting the AST (`evaluateFalse`), not by a SymPy flag.
- `parse_latex` checks for `\begin{cases}` and unmatched matrix delimiters before either backend runs. `strict` is ANTLR-only.
- Missing optional packages raise `ImportError` at call time.
- `parse_c(source)` reads `source` as a file if `os.path.exists(source)`, else as C text.
- `ast_parser.parse_expr` and `sympy_parser.parse_expr` are different functions.
