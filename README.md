# vn-einvoice-xml

[![CI](https://github.com/thanhan92f1/vn-einvoice-xml/actions/workflows/ci.yml/badge.svg)](https://github.com/thanhan92f1/vn-einvoice-xml/actions/workflows/ci.yml)

Read, check and export Vietnamese e-invoice XML files (hóa đơn điện tử)
in the format used since Decree 123/2020/ND-CP and Circular 78/2021/TT-BTC.
Python library and command line tool, no network access.

```console
$ vneinvoice check inbox/*.xml
inbox/0001.xml: OK
inbox/0002.xml: error: tax-mismatch: 10% of 4,500,000 is 450,000, but TThue is 405,000
inbox/0003.xml: warning: words-mismatch: amount in words 'Một triệu ba trăm nghìn đồng' does not spell 1,305,000

$ vneinvoice csv --items -o lines.csv inbox/*.xml     # UTF-8 with BOM, opens in Excel
```

## Why

Businesses in Vietnam receive purchase invoices as XML files (usually with
a PDF rendering) from dozens of different e-invoice providers. Before an
invoice is booked, an accountant has to confirm the seller's tax code, the
symbol and number, and that line amounts, the VAT summary, the grand total
and the amount in words agree. Doing that by eye on the PDF is slow and
misses errors that only exist in the XML, which is the legally valid copy.

The XML layout is public (the Tax Department's data format standard that
accompanies Circular 78), but providers differ in envelopes, namespaces and
which optional fields they fill. This library reads all of them into one
model, checks the arithmetic and identifiers, and exports CSV/JSON for
import into accounting software.

## Install

```sh
pip install "vn-einvoice-xml @ https://github.com/thanhan92f1/vn-einvoice-xml/releases/download/v0.1.0/vn_einvoice_xml-0.1.0-py3-none-any.whl"
```

Wheels and source archives are attached to each
[release](https://github.com/thanhan92f1/vn-einvoice-xml/releases) together
with `SHA256SUMS`. Python 3.10 or newer; the only dependency is
[defusedxml](https://pypi.org/project/defusedxml/).

## Command line

| Command | Purpose |
| --- | --- |
| `vneinvoice show FILE...` | Readable summary: symbol, number, parties, lines, totals. |
| `vneinvoice check FILE... [--strict] [--json]` | Run the checks below. Exit 1 on errors (or warnings with `--strict`), 2 if a file cannot be read. |
| `vneinvoice json FILE...` | The parsed invoice(s) as JSON (amounts as strings, no float rounding). |
| `vneinvoice csv FILE... [--items] [-o out.csv]` | One row per invoice (with error/warning counts), or one row per line item. |

`python -m vneinvoice` works too.

## Library

```python
from vneinvoice import parse_file, check

inv = parse_file("0002.xml")
print(inv.symbol, inv.number, inv.seller.tax_code, inv.total)
for issue in check(inv):
    print(issue.severity, issue.code, issue.message)
```

All amounts are `decimal.Decimal`. Missing elements are `None`; numbers that
cannot be parsed are listed in `inv.unparsed` and reported as `bad-number`.

## Checks

| Code | Severity | What is checked |
| --- | --- | --- |
| `missing-field` | error | Template, symbol, number, date, seller name and tax code, total. |
| `invalid-tax-code` | error | Seller and buyer MST: 10 digits (or 13 with branch suffix) and the official check digit. |
| `invalid-date` | error | `NLap` must be `YYYY-MM-DD`. |
| `bad-number` | error | Numeric elements that are not numbers. |
| `invalid-vat-rate` | error | `TSuat` must be a percentage, `KCT`, `KKKNT` or `KHAC:n%`. |
| `line-amount-mismatch` | error | Quantity x unit price - discount = line amount (1 đồng / 0.01 tolerance). |
| `subtotal-mismatch` | error | Goods lines minus trade discount lines = `TgTCThue`. |
| `tax-mismatch` | error | Each VAT summary row: base x rate = tax. |
| `total-tax-mismatch` | error | Sum of VAT summary rows = `TgTThue`. |
| `total-mismatch` | error | `TgTCThue + TgTThue + fees` (optionally minus `TTCKTMai`) = `TgTTTBSo`. |
| `tax-base-mismatch` | warning | Sum of VAT bases = `TgTCThue`. |
| `words-mismatch` | warning | `TgTTTBChu` spells the total (VND only; accepts linh/lẻ, ngàn/nghìn, tư/bốn, optional "không trăm"). |
| `invalid-template`, `invalid-symbol` | warning | Template is one digit; symbol looks like `C26TAA` / `K26TYY`. |
| `symbol-year-mismatch` | warning | The two-digit year in the symbol matches the issue date. |
| `missing-tax-authority-code` | warning | Symbols starting with `C` need an `MCCQT`. |
| `unsigned` | warning | No seller `Signature` element in `DSCKS/NBan`. |
| `unknown-item-kind` | warning | `TChat` outside 1-4. |

## Limitations

* **Signatures are not verified.** The tool only reports whether signature
  elements are present. Verifying XMLDSig needs the signer's certificate
  chain and revocation data; use the tax authority portal or a dedicated
  XMLDSig tool for that.
* The tool does not contact the tax authority, so it cannot tell whether an
  invoice was actually issued, cancelled or replaced. Look the invoice up on
  the official portal before relying on it.
* Only the Decree 123 / Circular 78 XML structure is supported. Older
  invoices under Circular 32/2011 and 39/2014 use different layouts.
* Tolerances are fixed (one đồng per rounded value for VND, one cent
  otherwise). Providers that round per line and per invoice differently
  may produce small `tax-mismatch` warnings on large invoices.
* Fields specific to petrol, electricity, export or stamp invoices are kept
  out of the model; they are parsed only if they use the common elements.
* This is an independent open-source tool, not affiliated with the General
  Department of Taxation or any e-invoice provider.

## License

MIT, see [LICENSE](LICENSE).
