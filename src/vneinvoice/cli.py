"""Command line interface: ``vneinvoice show|check|json|csv``."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections.abc import Sequence
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path
from typing import Any, Optional, TextIO

from . import __version__
from .checks import ERROR, check
from .model import Invoice
from .parser import InvoiceParseError, parse_file

INVOICE_COLUMNS = [
    "file",
    "template",
    "symbol",
    "number",
    "issue_date",
    "currency",
    "exchange_rate",
    "seller_tax_code",
    "seller_name",
    "buyer_tax_code",
    "buyer_name",
    "total_before_tax",
    "total_tax",
    "total",
    "tax_authority_code",
    "errors",
    "warnings",
]

ITEM_COLUMNS = [
    "file",
    "symbol",
    "number",
    "issue_date",
    "seller_tax_code",
    "line",
    "kind",
    "code",
    "name",
    "unit",
    "quantity",
    "unit_price",
    "discount_amount",
    "amount",
    "vat_rate",
]


def _s(v: Optional[object]) -> str:
    if v is None:
        return ""
    if isinstance(v, Decimal):
        return format(v, "f")
    return str(v)


def _load(paths: Sequence[str], err: TextIO) -> tuple[list[tuple[str, Invoice]], int]:
    out: list[tuple[str, Invoice]] = []
    failures = 0
    for p in paths:
        try:
            out.append((p, parse_file(p)))
        except (OSError, InvoiceParseError) as exc:
            print(f"vneinvoice: {p}: {exc}", file=err)
            failures += 1
    return out, failures


def _show(path: str, inv: Invoice, out: TextIO) -> None:
    print(f"{path}", file=out)
    print(f"  {inv.title or 'Invoice'}  {inv.template or '?'}{inv.symbol or '?'}"
          f"  No. {inv.number or '?'}  dated {inv.issue_date or '?'}", file=out)
    print(f"  seller: {inv.seller.name or '?'} (MST {inv.seller.tax_code or '?'})", file=out)
    buyer_id = f" (MST {inv.buyer.tax_code})" if inv.buyer.tax_code else ""
    print(f"  buyer:  {inv.buyer.name or inv.buyer.buyer_contact or '?'}{buyer_id}", file=out)
    for it in inv.items:
        if it.kind == 4:
            print(f"    -  {it.name or ''}", file=out)
            continue
        print(
            f"    {_s(it.line):>2} {it.name or '?'}: {_s(it.quantity)} {it.unit or ''} x "
            f"{_s(it.unit_price)} = {_s(it.amount)} (VAT {it.vat_rate or '-'})",
            file=out,
        )
    cur = inv.currency or "VND"
    print(f"  before tax {_s(inv.total_before_tax)}  VAT {_s(inv.total_tax)}  "
          f"total {_s(inv.total)} {cur}", file=out)
    if inv.tax_authority_code:
        print(f"  tax authority code: {inv.tax_authority_code}", file=out)


def main(argv: Optional[Sequence[str]] = None, out: TextIO = sys.stdout,
         err: TextIO = sys.stderr) -> int:
    """Entry point. Returns the process exit status."""
    ap = argparse.ArgumentParser(
        prog="vneinvoice",
        description="Read, check and export Vietnamese e-invoice XML files.",
    )
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = ap.add_subparsers(dest="command", required=True)

    p_show = sub.add_parser("show", help="print a readable summary")
    p_show.add_argument("files", nargs="+")

    p_check = sub.add_parser("check", help="validate totals, tax codes and fields")
    p_check.add_argument("files", nargs="+")
    p_check.add_argument("--strict", action="store_true", help="fail on warnings too")
    p_check.add_argument("--json", action="store_true", help="print issues as JSON")

    p_json = sub.add_parser("json", help="print invoices as JSON")
    p_json.add_argument("files", nargs="+")

    p_csv = sub.add_parser("csv", help="export invoices (or their lines) as CSV")
    p_csv.add_argument("files", nargs="+")
    p_csv.add_argument("--items", action="store_true", help="one row per line item")
    p_csv.add_argument("-o", "--output", help="write to a file instead of stdout")

    args = ap.parse_args(argv)
    invoices, failures = _load(args.files, err)

    if args.command == "show":
        for path, inv in invoices:
            _show(path, inv, out)
        return 1 if failures else 0

    if args.command == "json":
        docs = [{"file": p, **inv.to_dict()} for p, inv in invoices]
        json.dump(docs if len(args.files) > 1 else (docs[0] if docs else None), out,
                  ensure_ascii=False, indent=2)
        out.write("\n")
        return 1 if failures else 0

    if args.command == "check":
        status = 2 if failures else 0
        report: list[dict[str, Any]] = []
        for path, inv in invoices:
            issues = check(inv)
            report.append({"file": path, "issues": [asdict(i) for i in issues]})
            failing = [i for i in issues if i.severity == ERROR or args.strict]
            if failing and status == 0:
                status = 1
            if not args.json:
                if not issues:
                    print(f"{path}: OK", file=out)
                for i in issues:
                    print(f"{path}: {i.severity}: {i.code}: {i.message}", file=out)
        if args.json:
            json.dump(report, out, ensure_ascii=False, indent=2)
            out.write("\n")
        return status

    if args.output:
        with Path(args.output).open("w", encoding="utf-8-sig", newline="") as handle:
            _write_csv(handle, invoices, args.items)
    else:
        _write_csv(out, invoices, args.items)
    return 1 if failures else 0


def _write_csv(handle: TextIO, invoices: list[tuple[str, Invoice]], items: bool) -> None:
    w = csv.writer(handle)
    if items:
        w.writerow(ITEM_COLUMNS)
        for path, inv in invoices:
            for it in inv.items:
                w.writerow([path, _s(inv.symbol), _s(inv.number), _s(inv.issue_date),
                            _s(inv.seller.tax_code), _s(it.line), _s(it.kind), _s(it.code),
                            _s(it.name), _s(it.unit), _s(it.quantity), _s(it.unit_price),
                            _s(it.discount_amount), _s(it.amount), _s(it.vat_rate)])
        return
    w.writerow(INVOICE_COLUMNS)
    for path, inv in invoices:
        issues = check(inv)
        w.writerow([path, _s(inv.template), _s(inv.symbol), _s(inv.number),
                    _s(inv.issue_date), _s(inv.currency), _s(inv.exchange_rate),
                    _s(inv.seller.tax_code), _s(inv.seller.name),
                    _s(inv.buyer.tax_code), _s(inv.buyer.name),
                    _s(inv.total_before_tax), _s(inv.total_tax), _s(inv.total),
                    _s(inv.tax_authority_code),
                    sum(1 for i in issues if i.severity == ERROR),
                    sum(1 for i in issues if i.severity != ERROR)])

if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
