from __future__ import annotations

import pytest

from vneinvoice import spell, words_match


@pytest.mark.parametrize(
    ("amount", "words"),
    [
        (0, "không"),
        (5, "năm"),
        (10, "mười"),
        (11, "mười một"),
        (15, "mười lăm"),
        (21, "hai mươi mốt"),
        (24, "hai mươi bốn"),
        (55, "năm mươi lăm"),
        (101, "một trăm lẻ một"),
        (110, "một trăm mười"),
        (1_000, "một nghìn"),
        (1_005_000, "một triệu không trăm lẻ năm nghìn"),
        (1_305_000, "một triệu ba trăm lẻ năm nghìn"),
        (12_000_000_000, "mười hai tỷ"),
        (1_000_000_000_000, "một nghìn tỷ"),
        (1_002_000_000_000, "một nghìn không trăm lẻ hai tỷ"),
        (2_500_300_041, "hai tỷ năm trăm triệu ba trăm nghìn không trăm bốn mươi mốt"),
    ],
)
def test_spell(amount: int, words: str) -> None:
    assert spell(amount) == words


def test_spell_rejects_negative() -> None:
    with pytest.raises(ValueError, match="negative"):
        spell(-1)


@pytest.mark.parametrize(
    "text",
    [
        "Một triệu ba trăm linh năm nghìn đồng chẵn.",
        "một triệu ba trăm lẻ năm ngàn đồng",
        "Một triệu, ba trăm lẻ năm nghìn đồng./.",
    ],
)
def test_words_match_variants(text: str) -> None:
    assert words_match(1_305_000, text)


def test_words_match_optional_khong_tram() -> None:
    assert words_match(1_005_000, "Một triệu lẻ năm nghìn đồng")
    assert words_match(1_024, "Một nghìn không trăm hai mươi tư đồng")


def test_words_mismatch() -> None:
    assert not words_match(1_305_000, "Một triệu ba trăm nghìn đồng")
    assert not words_match(15, "mười năm mươi")
