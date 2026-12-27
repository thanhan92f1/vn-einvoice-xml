# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-12-27

### Added

- `vneinvoice` command (also `python -m vneinvoice`): `show` for a readable
  summary, `check` with text or JSON output and `--strict`, `json` for the
  parsed invoice, `csv` for one row per invoice or per line item.
- Wheel and source distribution attached to GitHub releases with
  SHA256SUMS.

- Parser for Decree 123 / Circular 78 invoice XML: bare `HDon` documents and
  transmission envelopes, with or without namespaces, through defusedxml.
- `Invoice` model with seller, buyer, line items, VAT summary, fees, totals,
  tax authority code and signature presence; `to_dict()` for JSON.
- `check()`: required fields, MST check digit, date, template and symbol
  format, symbol year, line, subtotal, VAT and grand total arithmetic,
  VAT rate values and amount-in-words comparison.
- `spell()` and `words_match()` for Vietnamese amounts in words.

[Unreleased]: https://github.com/thanhan92f1/vn-einvoice-xml/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/thanhan92f1/vn-einvoice-xml/releases/tag/v0.1.0
