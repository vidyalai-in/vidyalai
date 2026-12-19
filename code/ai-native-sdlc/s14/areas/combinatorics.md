# sympy/combinatorics

Permutations, permutation groups, finitely presented, free and polycyclic groups, plus subsets, partitions, Gray codes, Prufer codes, character tables and tensor canonicalization.

Test commands below were run here (WSL2); the time is pytest's reported duration. Run only the file you changed.

| Module | Holds | Test command (time) |
|---|---|---|
| `permutations.py` | `Permutation`, `Cycle`, `_af_*` list helpers | `python -m pytest -q sympy/combinatorics/tests/test_permutations.py` (0.41s) |
| `perm_groups.py` | `PermutationGroup`, `Coset`, `SymmetricPermutationGroup` | `python -m pytest -q sympy/combinatorics/tests/test_perm_groups.py` (1.87s) |
| `free_groups.py` | `FreeGroup`, `free_group()` | `python -m pytest -q sympy/combinatorics/tests/test_free_groups.py` (0.31s) |
| `fp_groups.py` | `FpGroup`, finitely presented group algorithms | `python -m pytest -q sympy/combinatorics/tests/test_fp_groups.py` (5.65s) |
| `coset_table.py` | `CosetTable`, coset enumeration | `python -m pytest -q sympy/combinatorics/tests/test_coset_table.py` (3.35s) |
| `homomorphisms.py` | `GroupHomomorphism`, `homomorphism()`, isomorphism | `python -m pytest -q sympy/combinatorics/tests/test_homomorphisms.py` (2.45s) |
| `polyhedron.py` | `Polyhedron`, `tetrahedron`, `cube`, `octahedron`, `dodecahedron`, `icosahedron` | `python -m pytest -q sympy/combinatorics/tests/test_polyhedron.py` (1.18s) |
| `named_groups.py` | `SymmetricGroup`, `CyclicGroup`, `DihedralGroup`, `AlternatingGroup`, `AbelianGroup`, `RubikGroup` | `python -m pytest -q sympy/combinatorics/tests/test_named_groups.py` (0.20s) |
| `generators.py` | `symmetric`, `cyclic`, `alternating`, `dihedral` generator iterators, `rubik` | `python -m pytest -q sympy/combinatorics/tests/test_generators.py` (0.23s) |
| `pc_groups.py` | `PolycyclicGroup`, `Collector` | `python -m pytest -q sympy/combinatorics/tests/test_pc_groups.py` (3.82s) |
| `subsets.py` | `Subset` | `python -m pytest -q sympy/combinatorics/tests/test_subsets.py` (0.23s) |
| `partitions.py` | `Partition`, `IntegerPartition`, `RGS_rank/unrank/enum` | `python -m pytest -q sympy/combinatorics/tests/test_partitions.py` (0.36s) |
| `prufer.py` | `Prufer` (tree and code conversion) | `python -m pytest -q sympy/combinatorics/tests/test_prufer.py` (0.23s) |
| `graycode.py` | `GrayCode` | `python -m pytest -q sympy/combinatorics/tests/test_graycode.py` (0.19s) |
| `character_table.py` | `CharacterTable` | `python -m pytest -q sympy/combinatorics/tests/test_character_table.py` (0.88s) |
| `util.py` | BSGS helpers used by `perm_groups.py` (`_base_ordering`, `_strip`) | `python -m pytest -q sympy/combinatorics/tests/test_util.py` (0.25s) |
| `tensor_can.py` | Tensor index canonicalization (used by `sympy/tensor`) | `python -m pytest -q sympy/combinatorics/tests/test_tensor_can.py` (0.55s) |

## Conventions and traps

- `a*b` applies `a` first: result is `b(a(i))` (`permutations.py:1344`). `Permutation.rmul(a, b)` is `a(b(i))` (`permutations.py:1255`), and `_af_rmul` takes its operands in the opposite order (`permutations.py:22`).
- `*` pads the shorter permutation to the longer one (`permutations.py:1344` docstring).
- `_af_*` helpers take and return plain lists (array form), not `Permutation` objects (`permutations.py:22-245`).
- `free_group(...)` returns a tuple `(group, *gens)`, not a group (`free_groups.py:20-42`).
- `generators.py` functions are generators yielding `Permutation`s (`generators.py:25`); `named_groups.py` functions return `PermutationGroup`s (`named_groups.py:258`).
- `sympy/combinatorics/__init__.py` does not export `coset_table`, `homomorphisms`, `util`, `testutil`, `tensor_can`, `galois`, `rewritingsystem`, `schur_number` or `group_numbers`; import them from their own module.
- Tests marked `@slow` are deselected by default (`pyproject.toml:82`). Run them with `-m slow`, e.g. `python -m pytest -q -m slow sympy/combinatorics/tests/test_coset_table.py` (1 passed, 3 deselected, 30.25s).
- `@XFAIL` tests in `test_perm_groups.py` (lines 443, 725) are expected failures.
- `Permutation.print_cyclic` is deprecated; control printing with `init_printing(perm_cyclic=...)` (`permutations.py:685`).
- `homomorphism(..., check=True)` verifies the mapping by default (`homomorphisms.py:432`).
- `PermutationGroup` derived properties (order, center, `is_sym`, ...) start as `None` and are cached on first use (`perm_groups.py:159-167`).
- `testutil.py` holds the verifiers tests call (`_verify_bsgs`, `_verify_centralizer`, `_cmp_perm_lists`); it is not a `test_*` file.
