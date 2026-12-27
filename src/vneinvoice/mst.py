"""Vietnamese tax identification numbers (mã số thuế, MST)."""

from __future__ import annotations

import re

_WEIGHTS = (31, 29, 23, 19, 17, 13, 7, 5, 3)
_PATTERN = re.compile(r"^(\d{10})(?:-?(\d{3}))?$")


def normalize_mst(value: str) -> str:
    """Strip spaces and dots; keep the optional ``-NNN`` branch suffix."""
    return re.sub(r"[\s.]", "", value)


def is_valid_mst(value: str) -> bool:
    """Return True for a 10-digit MST, or a 13-digit branch MST written as
    ``0123456789-001`` or ``0123456789001``, whose check digit is correct.

    The tenth digit is ``10 - (sum(d_i * w_i) mod 11)`` over the first nine
    digits with weights 31, 29, 23, 19, 17, 13, 7, 5, 3; bases for which the
    result would be 10 or 11 are never issued.
    """
    m = _PATTERN.match(normalize_mst(value))
    if not m:
        return False
    digits = m.group(1)
    if m.group(2) == "000":
        return False
    total = sum(int(d) * w for d, w in zip(digits[:9], _WEIGHTS, strict=True))
    check = 10 - total % 11
    return check < 10 and check == int(digits[9])
