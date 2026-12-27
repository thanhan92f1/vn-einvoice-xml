"""Consistency checks on a parsed invoice."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Optional

from .model import Invoice
from .mst import is_valid_mst
from .words import words_match

ERROR = "error"
WARNING = "warning"

#: Rates accepted in TSuat: percentages, KCT (not subject to VAT), KKKNT (not
#: declared/paid) and KHAC:<n>% for other rates.
_RATE = re.compile(r"^(?:\d{1,2}(?:\.\d+)?%|KCT|KKKNT|KHAC(?::\d{1,2}(?:\.\d+)?%)?)$")
_SYMBOL = re.compile(r"^([CK])(\d{2})([A-Z])([A-Z0-9]{2})$")
_DATE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")

_Add = Callable[[str, str, str], None]


@dataclass(frozen=True)
class Issue:
    """A problem found by :func:`check`."""

    severity: str
    code: str
    message: str


def _tolerance(inv: Invoice, lines: int = 1) -> Decimal:
    """Rounding slack: one đồng per rounded value for VND, one cent otherwise."""
    unit = Decimal(1) if (inv.currency or "VND").upper() == "VND" else Decimal("0.01")
    return unit * max(lines, 1)


def _rate_value(rate: Optional[str]) -> Optional[Decimal]:
    if not rate:
        return None
    m = re.search(r"(\d{1,2}(?:\.\d+)?)%$", rate)
    return Decimal(m.group(1)) / 100 if m else None


def _fmt(d: Decimal) -> str:
    return f"{d:,}"


def check(inv: Invoice) -> list[Issue]:
    """Return every problem found, errors first."""
    issues: list[Issue] = []

    def add(sev: str, code: str, msg: str) -> None:
        issues.append(Issue(sev, code, msg))

    for path, raw in inv.unparsed:
        add(ERROR, "bad-number", f"{path}: {raw!r} is not a number")

    required = {
        "TTChung/KHMSHDon (template)": inv.template,
        "TTChung/KHHDon (symbol)": inv.symbol,
        "TTChung/SHDon (number)": inv.number,
        "TTChung/NLap (issue date)": inv.issue_date,
        "NBan/Ten (seller name)": inv.seller.name,
        "NBan/MST (seller tax code)": inv.seller.tax_code,
        "TToan/TgTTTBSo (total)": inv.total,
    }
    for label, value in required.items():
        if value is None:
            add(ERROR, "missing-field", f"{label} is missing")

    if inv.seller.tax_code and not is_valid_mst(inv.seller.tax_code):
        add(ERROR, "invalid-tax-code", f"seller tax code {inv.seller.tax_code} is not valid")
    if inv.buyer.tax_code and not is_valid_mst(inv.buyer.tax_code):
        add(ERROR, "invalid-tax-code", f"buyer tax code {inv.buyer.tax_code} is not valid")

    year: Optional[int] = None
    if inv.issue_date:
        m = _DATE.match(inv.issue_date)
        if not m:
            add(ERROR, "invalid-date", f"issue date {inv.issue_date!r} is not YYYY-MM-DD")
        else:
            year = int(m.group(1))
    if inv.template and not re.fullmatch(r"[1-9]", inv.template):
        add(WARNING, "invalid-template", f"template {inv.template!r} should be a single digit 1-9")
    if inv.symbol:
        sm = _SYMBOL.match(inv.symbol.upper())
        if not sm:
            add(WARNING, "invalid-symbol", f"symbol {inv.symbol!r} is not like C26TAA or K26TYY")
        elif year is not None and int(sm.group(2)) != year % 100:
            add(
                WARNING,
                "symbol-year-mismatch",
                f"symbol {inv.symbol} is for 20{sm.group(2)}, invoice dated {inv.issue_date}",
            )
    if inv.has_tax_authority_code and not inv.tax_authority_code:
        add(WARNING, "missing-tax-authority-code", "symbol starts with C but MCCQT is missing")

    _check_items(inv, add)
    _check_totals(inv, add)

    if not inv.seller_signed:
        add(WARNING, "unsigned", "no seller signature found in DSCKS/NBan")

    order = {ERROR: 0, WARNING: 1}
    issues.sort(key=lambda i: order.get(i.severity, 2))
    return issues


def _check_items(inv: Invoice, add: _Add) -> None:
    tol = _tolerance(inv)
    for idx, it in enumerate(inv.items, start=1):
        label = f"line {it.line if it.line is not None else idx}"
        if it.kind is not None and it.kind not in (1, 2, 3, 4):
            add(WARNING, "unknown-item-kind", f"{label}: TChat {it.kind} is not 1-4")
        if it.vat_rate and not _RATE.match(it.vat_rate):
            add(ERROR, "invalid-vat-rate", f"{label}: VAT rate {it.vat_rate!r} is not valid")
        if it.kind in (None, 1) and it.quantity is not None and it.unit_price is not None:
            expected = it.quantity * it.unit_price - (it.discount_amount or 0)
            if it.amount is None:
                add(ERROR, "missing-amount", f"{label}: quantity and price given but no ThTien")
            elif abs(expected - it.amount) > tol:
                add(
                    ERROR,
                    "line-amount-mismatch",
                    f"{label}: {it.quantity} x {_fmt(it.unit_price)} - discount = "
                    f"{_fmt(expected)}, but ThTien is {_fmt(it.amount)}",
                )


def _check_totals(inv: Invoice, add: _Add) -> None:
    goods = [i.amount for i in inv.items if i.kind in (None, 1) and i.amount is not None]
    discounts = [i.amount for i in inv.items if i.kind == 3 and i.amount is not None]
    lines = len(goods) + len(discounts)

    if inv.total_before_tax is not None and goods:
        tol = _tolerance(inv, lines)
        net = sum(goods, Decimal(0)) - sum((abs(d) for d in discounts), Decimal(0))
        if abs(net - inv.total_before_tax) > tol:
            add(
                ERROR,
                "subtotal-mismatch",
                f"line amounts add up to {_fmt(net)} but TgTCThue is {_fmt(inv.total_before_tax)}",
            )

    if inv.tax_lines:
        for tl in inv.tax_lines:
            rate = _rate_value(tl.rate)
            if tl.rate and not _RATE.match(tl.rate):
                add(ERROR, "invalid-vat-rate", f"tax summary rate {tl.rate!r} is not valid")
            if rate is None or tl.taxable_amount is None or tl.tax_amount is None:
                continue
            expected = (tl.taxable_amount * rate).quantize(Decimal(1), rounding=ROUND_HALF_UP)
            if abs(expected - tl.tax_amount) > _tolerance(inv, max(lines, 1)):
                add(
                    ERROR,
                    "tax-mismatch",
                    f"{tl.rate} of {_fmt(tl.taxable_amount)} is {_fmt(expected)}, "
                    f"but TThue is {_fmt(tl.tax_amount)}",
                )
        taxed = [t.tax_amount for t in inv.tax_lines if t.tax_amount is not None]
        if inv.total_tax is not None and taxed:
            s = sum(taxed, Decimal(0))
            if abs(s - inv.total_tax) > _tolerance(inv):
                add(
                    ERROR,
                    "total-tax-mismatch",
                    f"tax summary adds up to {_fmt(s)} but TgTThue is {_fmt(inv.total_tax)}",
                )
        bases = [t.taxable_amount for t in inv.tax_lines if t.taxable_amount is not None]
        if inv.total_before_tax is not None and bases:
            s = sum(bases, Decimal(0))
            if abs(s - inv.total_before_tax) > _tolerance(inv):
                add(
                    WARNING,
                    "tax-base-mismatch",
                    f"tax summary bases add up to {_fmt(s)} but TgTCThue is "
                    f"{_fmt(inv.total_before_tax)}",
                )

    if inv.total is not None and inv.total_before_tax is not None:
        fees = inv.total_fees
        if fees is None:
            fees = sum((f.amount for f in inv.fees if f.amount is not None), Decimal(0))
        base = inv.total_before_tax + (inv.total_tax or 0) + fees
        candidates = [base]
        if inv.total_trade_discount:
            candidates.append(base - inv.total_trade_discount)
        if all(abs(c - inv.total) > _tolerance(inv) for c in candidates):
            add(
                ERROR,
                "total-mismatch",
                f"TgTCThue + TgTThue + fees = {_fmt(base)} but TgTTTBSo is {_fmt(inv.total)}",
            )

    if (
        inv.total is not None
        and inv.total_in_words
        and (inv.currency or "VND").upper() == "VND"
        and inv.total >= 0
        and inv.total == inv.total.to_integral_value()
        and not words_match(int(inv.total), inv.total_in_words)
    ):
        add(
            WARNING,
            "words-mismatch",
            f"amount in words {inv.total_in_words!r} does not spell {_fmt(inv.total)}",
        )

