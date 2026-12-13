"""Money values stored as integer minor units (cents)."""

from __future__ import annotations

from dataclasses import dataclass

from app.errors import CurrencyMismatchError, ValidationError

_SYMBOLS = {"USD": "$", "EUR": "€", "GBP": "£", "INR": "₹"}


@dataclass(frozen=True, order=False)
class Money:
    """An amount of money in a single currency.

    Attributes:
        cents: The amount in minor units (for USD, cents). May be negative.
        currency: ISO 4217 currency code, for example "USD".
    """

    cents: int
    currency: str = "USD"

    def __post_init__(self):
        if not isinstance(self.cents, int) or isinstance(self.cents, bool):
            raise ValidationError(f"Money needs integer cents, got {self.cents!r}")
        if len(self.currency) != 3 or not self.currency.isupper():
            raise ValidationError(f"bad currency code {self.currency!r}")

    @classmethod
    def zero(cls, currency: str = "USD") -> "Money":
        """Return a zero amount.

        Args:
            currency: ISO 4217 currency code.

        Returns:
            Money: zero in that currency.
        """
        return cls(0, currency)

    @classmethod
    def parse(cls, text: str, currency: str = "USD") -> "Money":
        """Parse a decimal string such as "12.50" into Money.

        Args:
            text: A decimal amount with at most two fractional digits.
            currency: ISO 4217 currency code.

        Returns:
            Money: the parsed amount.

        Raises:
            ValidationError: if the text is not a valid amount.
        """
        s = text.strip().replace(",", "")
        neg = s.startswith("-")
        if neg:
            s = s[1:]
        whole, _, frac = s.partition(".")
        if not whole.isdigit() or (frac and (not frac.isdigit() or len(frac) > 2)):
            raise ValidationError(f"cannot parse amount {text!r}")
        cents = int(whole) * 100 + int(frac.ljust(2, "0") or 0)
        return cls(-cents if neg else cents, currency)

    def _check(self, other: "Money") -> None:
        if not isinstance(other, Money):
            raise TypeError(f"expected Money, got {type(other).__name__}")
        if other.currency != self.currency:
            raise CurrencyMismatchError(self.currency, other.currency)

    def __add__(self, other: "Money") -> "Money":
        self._check(other)
        return Money(self.cents + other.cents, self.currency)

    def __sub__(self, other: "Money") -> "Money":
        self._check(other)
        return Money(self.cents - other.cents, self.currency)

    def __mul__(self, qty: int) -> "Money":
        if not isinstance(qty, int) or isinstance(qty, bool):
            raise TypeError("Money can only be multiplied by an int quantity")
        return Money(self.cents * qty, self.currency)

    __rmul__ = __mul__

    def __neg__(self) -> "Money":
        return Money(-self.cents, self.currency)

    def __lt__(self, other: "Money") -> bool:
        self._check(other)
        return self.cents < other.cents

    def __le__(self, other: "Money") -> bool:
        self._check(other)
        return self.cents <= other.cents

    def __gt__(self, other: "Money") -> bool:
        self._check(other)
        return self.cents > other.cents

    def __ge__(self, other: "Money") -> bool:
        self._check(other)
        return self.cents >= other.cents

    def is_zero(self) -> bool:
        """Return True if the amount is exactly zero."""
        return self.cents == 0

    def percent_bps(self, bps: int) -> "Money":
        """Return a percentage of this amount, given in basis points.

        Rounds half to even, so 1 bp of 50 cents is 0 cents and of 150 cents is 2 cents.

        Args:
            bps: The rate in basis points (1% = 100 bps).

        Returns:
            Money: the rounded share of this amount.
        """
        if not isinstance(bps, int):
            raise TypeError("rates are integer basis points")
        q, r = divmod(self.cents * bps, 10_000)
        if r * 2 > 10_000 or (r * 2 == 10_000 and q % 2 == 1):
            q += 1
        return Money(q, self.currency)

    def min(self, other: "Money") -> "Money":
        """Return the smaller of two amounts in the same currency."""
        self._check(other)
        return self if self.cents <= other.cents else other

    def format(self) -> str:
        """Format for display, for example "$12.50" or "-€3.05".

        Returns:
            str: the amount with its currency symbol.
        """
        sym = _SYMBOLS.get(self.currency, self.currency + " ")
        sign = "-" if self.cents < 0 else ""
        whole, frac = divmod(abs(self.cents), 100)
        return f"{sign}{sym}{whole:,}.{frac:02d}"

    def __str__(self) -> str:
        return self.format()
