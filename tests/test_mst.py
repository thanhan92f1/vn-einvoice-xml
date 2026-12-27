from __future__ import annotations

import pytest

from vneinvoice import is_valid_mst, normalize_mst


@pytest.mark.parametrize(
    "value",
    ["0109109100", "0312345673", "0109109100-001", "0109109100001", " 0312 345 673 "],
)
def test_valid(value: str) -> None:
    assert is_valid_mst(value)


@pytest.mark.parametrize(
    "value",
    [
        "",
        "0109109101",  # wrong check digit
        "010910910",  # too short
        "01091091000",  # 11 digits
        "0109109100-000",  # branch 000 is never issued
        "0109109100-01",
        "abcdefghij",
        "0000000000",  # check digit would be 10
    ],
)
def test_invalid(value: str) -> None:
    assert not is_valid_mst(value)


def test_normalize() -> None:
    assert normalize_mst(" 0109.109.100 ") == "0109109100"
