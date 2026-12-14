"""Logging setup shared by every shopbill module."""

import logging
import os

_ROOT = "shopbill"
_configured = False


def _configure() -> None:
    global _configured
    if _configured:
        return
    root = logging.getLogger(_ROOT)
    level = os.environ.get("SHOPBILL_LOG_LEVEL", "WARNING").upper()
    root.setLevel(getattr(logging, level, logging.WARNING))
    if not root.handlers:
        h = logging.StreamHandler()
        h.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
        )
        root.addHandler(h)
    _configured = True


def get_logger(name: str) -> logging.Logger:
    """Return a logger under the "shopbill" hierarchy.

    Args:
        name: Usually the caller's ``__name__``.

    Returns:
        logging.Logger: a child of the "shopbill" logger, so one setting controls all output.
    """
    _configure()
    if name.startswith(_ROOT + "."):
        return logging.getLogger(name)
    return logging.getLogger(f"{_ROOT}.{name}")
