"""Read, check and export Vietnamese e-invoice XML (hóa đơn điện tử).

>>> from vneinvoice import parse_file, check
>>> inv = parse_file("invoice.xml")  # doctest: +SKIP
>>> [i.code for i in check(inv)]  # doctest: +SKIP
[]
"""

from __future__ import annotations

from .checks import ERROR, WARNING, Issue, check
from .model import Fee, Invoice, Item, Party, TaxLine
from .mst import is_valid_mst, normalize_mst
from .parser import InvoiceParseError, parse, parse_file
from .words import spell, words_match

__all__ = [
    "ERROR",
    "WARNING",
    "Fee",
    "Invoice",
    "InvoiceParseError",
    "Issue",
    "Item",
    "Party",
    "TaxLine",
    "check",
    "is_valid_mst",
    "normalize_mst",
    "parse",
    "parse_file",
    "spell",
    "words_match",
]

__version__ = "0.1.0"
