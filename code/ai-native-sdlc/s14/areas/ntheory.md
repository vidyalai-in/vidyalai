# sympy/ntheory: notes for agents

Number theory: primes, factorization, residues, partitions, continued fractions and related integer utilities.

Times are wall-clock from `time` in this sandbox, including ~3-5 s of SymPy import. Never run the whole suite.

| Module | Holds | Test file and command | Time |
|---|---|---|---|
| `factor_.py` | factorint, primefactors, divisors family, perfect/abundant tests, pollard_rho/pollard_pm1, `factor_cache` | `tests/test_factor_.py`: `python -m pytest -q sympy/ntheory/tests/test_factor_.py` | 3.4 s |
| `primetest.py` | isprime, pseudoprime tests, Lucas/strong tests, Proth, Mersenne checks | `tests/test_primetest.py`: `python -m pytest -q sympy/ntheory/tests/test_primetest.py` | 5.0 s |
| `generate.py` | `Sieve` class and shared `sieve`, prime, primepi, nextprime, primerange, randprime, primorial | `tests/test_generate.py`: `python -m pytest -q sympy/ntheory/tests/test_generate.py` | 7.5 s |
| `residue_ntheory.py` | n_order, primitive_root, sqrt_mod, nthroot_mod, discrete_log, quadratic and polynomial congruences | `tests/test_residue.py`: `python -m pytest -q sympy/ntheory/tests/test_residue.py` | 16.8 s |
| `modular.py` | crt, solve_congruence, symmetric_residue | `tests/test_modular.py`: `python -m pytest -q sympy/ntheory/tests/test_modular.py` | 7.4 s |
| `partitions_.py` | npartitions | `tests/test_partitions.py`: `python -m pytest -q sympy/ntheory/tests/test_partitions.py` | 7.4 s |
| `continued_fraction.py` | continued_fraction, periodic and iterator forms, reduce, convergents | `tests/test_continued_fraction.py`: `python -m pytest -q sympy/ntheory/tests/test_continued_fraction.py` | 8.0 s |
| `egyptian_fraction.py` | egyptian_fraction with four algorithms | `tests/test_egyptian_fraction.py`: `python -m pytest -q sympy/ntheory/tests/test_egyptian_fraction.py` | 7.9 s |
| `ecm.py` | `Point`, ecm | `tests/test_ecm.py`: `python -m pytest -q sympy/ntheory/tests/test_ecm.py` | 6.9 s |
| `qs.py` | qs, qs_factor | `tests/test_qs.py`: `python -m pytest -q sympy/ntheory/tests/test_qs.py` | 7.7 s |
| `elliptic_curve.py` | `EllipticCurve`, `EllipticCurvePoint` | `tests/test_elliptic_curve.py`: `python -m pytest -q sympy/ntheory/tests/test_elliptic_curve.py` | 5.2 s |
| `digits.py` | digits, count_digits, is_palindromic | `tests/test_digits.py`: `python -m pytest -q sympy/ntheory/tests/test_digits.py` | 4.0 s for `digits`, `bbp_pi`, `multinomial` run together |
| `multinomial.py` | binomial and multinomial coefficient dicts | `tests/test_multinomial.py`: `python -m pytest -q sympy/ntheory/tests/test_multinomial.py` | (same run) |
| `bbp_pi.py` | pi_hex_digits | `tests/test_bbp_pi.py`: `python -m pytest -q sympy/ntheory/tests/test_bbp_pi.py` | (same run) |

`tests/test_hypothesis.py` holds Hypothesis property tests; I did not time it.

Conventions and traps (all from the code):
- Deprecated since 1.13 but still exported here: totient, reduced_totient, divisor_sigma, udivisor_sigma, primenu, primeomega, primepi, npartitions, legendre_symbol, jacobi_symbol, mobius. Their new home is `sympy.functions.combinatorial.numbers`.
- Import gmpy-backed helpers (gcd, invert, sqrt, is_square, ...) from `sympy.external.gmpy`, not gmpy2 directly.
- Public functions coerce input with `as_int` from `sympy.utilities.misc` (e.g. `divisors` at factor_.py:1890 uses `as_int(abs(n))`).
- Randomized routines are seeded: pollard_rho, pollard_pm1, ecm, qs and qs_factor default to `seed=1234`. Seeds go through `sympy.core.random._randint`; `None` gives a random seed.
- `factor_cache = FactorCache(maxsize=1000)` (factor_.py:775) is a module-level cache that factorint fills. A test that mutates it is marked `@pytest.mark.thread_unsafe` (test_factor_.py:217).
- `isprime` is definitive for n < 2^64 and probabilistic above that (primetest.py:641-644).
- `MERSENNE_PRIME_EXPONENTS` (primetest.py:26) must be extended when new Mersenne primes are found, per the comment at primetest.py:24.
- `sieve = Sieve()` (generate.py:481) is shared state that grows on demand.
- factorint returns a dict; `multiple=True` returns a list and `visual=True` returns a Mul. A low `limit` can leave a composite cofactor as a key (see its docstring). primefactors returns a sorted list and never returns -1 or 0.
- egyptian_fraction takes the algorithm name as an exact string; any other value raises ValueError.
- `@slow` (sympy.testing.pytest) marks slow tests. Root `conftest.py` skips only the groups from `.ci/durations.json` when `--quickcheck` or `--veryquickcheck` is passed.
- New public names must be added to `__all__` in `__init__.py` to be exported from `sympy.ntheory`.
- factor_.py imports primetest, generate, digits and ecm, so changes in those modules affect factorint.
