"""Prime numbers."""


def is_prime(n):
    """Return True if the integer `n` is prime (numbers below 2 are not).

    >>> [k for k in range(12) if is_prime(k)]
    [2, 3, 5, 7, 11]
    """
    if n < 2:
        return False
    i = 2
    while i * i <= n:
        if n % i == 0:
            return False
        i += 1
    return True


def primes_up_to(n):
    """Return the list of all primes <= n, in increasing order ([] if n < 2).

    >>> primes_up_to(20)
    [2, 3, 5, 7, 11, 13, 17, 19]
    """
    if n < 2:
        return []
    sieve = [True] * (n + 1)
    sieve[0] = sieve[1] = False
    for i in range(2, int(n ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i::i] = [False] * len(sieve[i * i::i])
    return [i for i, p in enumerate(sieve) if p]
