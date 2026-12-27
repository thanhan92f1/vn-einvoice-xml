"""Spell amounts in Vietnamese the way invoices print "số tiền bằng chữ"."""

from __future__ import annotations

import re
import unicodedata

_DIGITS = ("không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín")
_SCALES = ("", "nghìn", "triệu", "tỷ")


def _three(n: int, full: bool) -> list[str]:
    """Spell 0..999. ``full`` forces "không trăm" for groups after the first."""
    hundreds, rest = divmod(n, 100)
    tens, ones = divmod(rest, 10)
    out: list[str] = []
    if hundreds or full:
        out += [_DIGITS[hundreds], "trăm"]
    if tens == 0:
        if ones:
            if out:
                out.append("lẻ")
            out.append(_DIGITS[ones])
        return out
    if tens == 1:
        out.append("mười")
    else:
        out += [_DIGITS[tens], "mươi"]
    if ones == 1 and tens >= 2:
        out.append("mốt")
    elif ones == 5:
        out.append("lăm")
    elif ones:
        out.append(_DIGITS[ones])
    return out


def spell(amount: int) -> str:
    """Spell a non-negative whole amount, e.g. ``1305000`` ->
    ``"một triệu ba trăm lẻ năm nghìn"``. Groups beyond tỷ repeat the scale
    ("nghìn tỷ", "triệu tỷ")."""
    if amount < 0:
        raise ValueError("amount must not be negative")
    if amount == 0:
        return "không"
    groups: list[int] = []
    while amount:
        amount, g = divmod(amount, 1000)
        groups.append(g)
    words: list[str] = []
    for i in range(len(groups) - 1, -1, -1):
        g = groups[i]
        if g == 0:
            # A whole tỷ block of zeros still needs its "tỷ" when higher
            # groups exist (1 000 000 000 000 = "một nghìn tỷ").
            if i % 3 == 0 and i > 0 and words and words[-1] != "tỷ":
                words.append("tỷ")
            continue
        words += _three(g, full=bool(words))
        scale = _SCALES[i % 3] if i % 3 else ""
        if scale:
            words.append(scale)
        if i > 0 and i % 3 == 0:
            words.append("tỷ")
    return " ".join(words)


_VARIANTS = {
    "ngàn": "nghìn",
    "tỉ": "tỷ",
    "linh": "lẻ",
    "tư": "bốn",
    "mốt": "một",
    "lăm": "năm",
    "nhăm": "năm",
}
_NOISE = {"đồng", "chẵn", "chẳn", "vnđ", "vnd", "việt", "nam", "và"}


def normalize_words(text: str) -> list[str]:
    """Lower-case, drop punctuation, currency words and spelling variants so
    two renderings of the same amount compare equal."""
    text = unicodedata.normalize("NFC", text).lower()
    tokens = [t for t in re.split(r"[^\w]+", text) if t]
    tokens = [_VARIANTS.get(t, t) for t in tokens if t not in _NOISE]
    out: list[str] = []
    i = 0
    while i < len(tokens):
        # "không trăm" in a middle group is optional in practice.
        if tokens[i] == "không" and i + 1 < len(tokens) and tokens[i + 1] == "trăm":
            i += 2
            continue
        out.append(tokens[i])
        i += 1
    return out


def words_match(amount: int, text: str) -> bool:
    """True when ``text`` spells ``amount`` (ignoring variants and noise)."""
    return normalize_words(spell(amount)) == normalize_words(text)
