"""Exception types for shopbill."""


class AppError(Exception):
    """Base class for every error shopbill raises on purpose."""


class ValidationError(AppError):
    """An argument or record failed validation."""


class NotFoundError(AppError):
    """A product, SKU or record does not exist."""

    def __init__(self, kind: str, key: str):
        super().__init__(f"{kind} not found: {key}")
        self.kind = kind
        self.key = key


class CurrencyMismatchError(AppError):
    """Two amounts in different currencies were combined."""

    def __init__(self, left: str, right: str):
        super().__init__(f"cannot combine {left} and {right}")
        self.left = left
        self.right = right


class InsufficientStockError(AppError):
    """A reservation asked for more units than are available."""

    def __init__(self, sku: str, wanted: int, available: int):
        super().__init__(f"{sku}: wanted {wanted}, only {available} available")
        self.sku = sku
        self.wanted = wanted
        self.available = available
