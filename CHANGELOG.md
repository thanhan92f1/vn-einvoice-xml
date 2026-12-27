# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Parser for Decree 123 / Circular 78 invoice XML: bare `HDon` documents and
  transmission envelopes, with or without namespaces, through defusedxml.
- `Invoice` model with seller, buyer, line items, VAT summary, fees, totals,
  tax authority code and signature presence; `to_dict()` for JSON.
- `check()`: required fields, MST check digit, date, template and symbol
  format, symbol year, line, subtotal, VAT and grand total arithmetic,
  VAT rate values and amount-in-words comparison.
- `spell()` and `words_match()` for Vietnamese amounts in words.
