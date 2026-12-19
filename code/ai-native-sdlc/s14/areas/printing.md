# sympy/printing notes

Turns SymPy expressions into text: str, LaTeX, 2D pretty text, MathML, and source code (C, Fortran, Python, etc.). Each output format is a `Printer` subclass.

## Main modules
- `printer.py`: `Printer` base class; dispatch in `_print`, settings handling, `emptyPrinter`.
- `str.py`: `StrPrinter` and `sstr()`, the default printer; base for `CodePrinter`.
- `latex.py`: `LatexPrinter`, `latex()`, `print_latex()`, `multiline_latex()`.
- `pretty/pretty.py`: `PrettyPrinter`, `pretty()`, `pretty_print()`. `pretty/stringpict.py` holds the 2D layout (`stringPict`, `prettyForm`); `pretty/pretty_symbology.py` holds Unicode/ASCII symbols.
- `codeprinter.py`: `CodePrinter` (shared base of the code printers), plus `ccode`, `fcode`, `cxxcode`, `rust_code`.
- `precedence.py`: `precedence()` and the `PRECEDENCE*` tables that decide parenthesization.
- `conventions.py`: `split_super_sub()` for `_`/`__` sub- and superscripts in symbol names.
- `mathml.py`: `MathMLContentPrinter` and `MathMLPresentationPrinter`.
- `pycode.py`: `PythonCodePrinter`, `MpmathPrinter`, `CmathPrinter`, `SymPyPrinter`; `numpy.py` builds on these.
- `repr.py`: `ReprPrinter` and `srepr()`.
- `defaults.py`: only the `DefaultPrinting` alias for `Printable`.

## Tests (run from the repo root; wall-clock times on this machine)
- `printer.py` has no test file of its own; `str.py` tests cover it.
- `str.py`, `printer.py`: `python -m pytest -q sympy/printing/tests/test_str.py` (119 passed, 4.7s)
- `latex.py`: `python -m pytest -q sympy/printing/tests/test_latex.py` (178 passed, 2 xfailed, 7.3s)
- `pretty/pretty.py`: `python -m pytest -q sympy/printing/pretty/tests/test_pretty.py` (163 passed, 7.2s)
- `codeprinter.py`: `python -m pytest -q sympy/printing/tests/test_codeprinter.py` (run with the next two: 20 passed, 1 xfailed, 3.5s total)
- `precedence.py`: `python -m pytest -q sympy/printing/tests/test_precedence.py` (same run as above)
- `conventions.py`: `python -m pytest -q sympy/printing/tests/test_conventions.py` (same run as above)
- `mathml.py`: `python -m pytest -q sympy/printing/tests/test_mathml.py` (run with the next two: 191 passed, 1 xfailed, 4.9s total)
- `pycode.py`: `python -m pytest -q sympy/printing/tests/test_pycode.py` (same run as above)
- `repr.py`: `python -m pytest -q sympy/printing/tests/test_repr.py` (same run as above)

## Conventions and traps (from the code)
- `Printer._print` order: (1) the object's own method named by `printmethod`, e.g. `_latex`, if it has one; (2) `_print_<ClassName>` for each class in the MRO; (3) `emptyPrinter`, which returns `str(expr)`. To change output for a node type, add `_print_<Class>` to the printer.
- Lookup is by class name, and `precedence()` also matches by name. For applied undefined functions the lookup is cut off, so `Function('gamma')(x)` does not use `_print_gamma`. For a concrete `Function` subclass, only classes with the object's own name, or names ending in `Base`, are searched.
- Every setting must appear as a key in the class's `_default_settings`. `Printer.__init__` raises `TypeError` for unknown keys.
- `set_global_settings()` skips `None` values and affects only keys already in `_default_settings`.
- Printers compare equal when type and `_settings` match; `_context` and `_print_level` are ignored.
- `_print_level` counts recursion depth. `StrPrinter._print_Float` uses it when `full_prec="auto"` (str.py:860).
- `precedence()` checks an object's `.precedence` attribute first. `PRECEDENCE_TRADITIONAL` is a separate table that puts Integral, Sum, Product, Limit and Derivative at Mul level.
- `CodePrinter` subclasses `StrPrinter`; `NumPyPrinter` sets its own `printmethod` in `__init__` before calling `super().__init__`.
- Public functions must be added both to the imports and to `__all__` in `__init__.py`.
- `tests/test_mul_factor_staging.py` is a regression test across several code printers for nested Mul/Pow reciprocals; it does not map to one module.
