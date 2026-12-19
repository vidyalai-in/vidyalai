# sympy/physics: agent notes

Symbolic models of physics: mechanics, vector algebra, quantum, units, control, beams, optics, biomechanics, plus standalone formulas. Import as `sympy.physics.<area>`.

Run tests from the repo root. Times are single wall-clock runs, rounded, including about 4 s of pytest startup. `pyproject.toml` deselects `@slow`/`tooslow` tests by default, so "N deselected" is expected.

| Module | Holds | Test file and command | Time |
|---|---|---|---|
| `vector/vector.py` | `Vector`, `VectorTypeError` | `python -m pytest -q sympy/physics/vector/tests/test_vector.py` | ~6 s |
| `vector/frame.py` | `ReferenceFrame`, `CoordinateSym` | `python -m pytest -q sympy/physics/vector/tests/test_frame.py` | ~8 s |
| `mechanics/kane.py` | `KanesMethod` | `python -m pytest -q sympy/physics/mechanics/tests/test_kane.py` | ~8 s |
| `mechanics/system.py` | `System`, `SymbolicSystem` | `python -m pytest -q sympy/physics/mechanics/tests/test_system.py` | ~5 s |
| `quantum/state.py` | `Ket`, `Bra`, time-dependent and orthogonal states | `python -m pytest -q sympy/physics/quantum/tests/test_state.py` | ~5 s |
| `quantum/gate.py` | `Gate`, one- and two-qubit gates (`HadamardGate`, `CNotGate`, ...) | `python -m pytest -q sympy/physics/quantum/tests/test_gate.py` | ~5 s |
| `units/quantities.py` | `Quantity`, `PhysicalConstant` | `python -m pytest -q sympy/physics/units/tests/test_quantities.py` | ~5 s |
| `control/lti.py` | `TransferFunction`, `Series`, `Feedback`, state space | `python -m pytest -q sympy/physics/control/tests/test_lti.py` | ~29 s |
| `continuum_mechanics/beam.py` | `Beam`, `Beam3D` | `python -m pytest -q sympy/physics/continuum_mechanics/tests/test_beam.py` | ~18 s |
| `optics/gaussopt.py` | `RayTransferMatrix` and subclasses, `GeometricRay`, `BeamParameter` | `python -m pytest -q sympy/physics/optics/tests/test_gaussopt.py` | ~4 s |
| `biomechanics/musculotendon.py` | `MusculotendonBase`, `MusculotendonDeGroote2016` | `python -m pytest -q sympy/physics/biomechanics/tests/test_musculotendon.py` | ~4 s |
| `hep/gamma_matrices.py` | gamma-matrix algebra | `python -m pytest -q sympy/physics/hep/tests/test_gamma_matrices.py` | ~9 s |
| `wigner.py` | 3j/6j/9j, Clebsch-Gordan, Racah, Gaunt | `python -m pytest -q sympy/physics/tests/test_clebsch_gordan.py` | ~5 s |
| `secondquant.py` | `Dagger`, creators/annihilators, Fock states | `python -m pytest -q sympy/physics/tests/test_secondquant.py` | ~8 s |
| `paulialgebra.py` | `Pauli`, a `Symbol` subclass | `python -m pytest -q sympy/physics/tests/test_paulialgebra.py` | ~4 s |
| `hydrogen.py`, `sho.py` | hydrogen and 3D oscillator radial wavefunctions | `python -m pytest -q sympy/physics/tests/test_hydrogen.py` (and `test_sho.py`) | ~5 s each |

Conventions and traps, from the code:
- `Dagger` exists twice: `quantum/dagger.py` (subclasses `adjoint`) and `secondquant.py:98` (subclasses `Expr`). Import the one you need.
- `wigner.py` has no `test_wigner.py`; its tests are in `tests/test_clebsch_gordan.py`.
- `Quantity.set_global_relative_scale_factor` writes class-level dicts shared by all unit systems (`units/quantities.py:69-70`, `units/dimensions.py:34`), so scale factors persist across calls.
- `init_vprinting` (`vector/printing.py:332`) and `mechanics_printing` (`mechanics/functions.py:39`) change printing for the whole session.
- `_check_frame` (`vector/frame.py:1573`) raises `VectorTypeError` for anything that is not a `ReferenceFrame`.
- Deprecations call `sympy_deprecation_warning` with `deprecated_since_version` and `active_deprecations_target` (`quantum/operator.py:289`).
- Mark slow tests with `@slow` from `sympy.testing.pytest`; `test_beam.py` has three.
- `biomechanics/_mixin.py` is private (`_NamedMixin`), for internal use only.
