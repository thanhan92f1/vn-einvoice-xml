# Contributing

Thanks for your interest in vn-einvoice-xml.

## Ground rules

* **Never commit real invoices.** They contain tax codes, names, addresses
  and amounts of real businesses. Build synthetic samples instead: invent
  names, use tax codes with a valid check digit that you made up, and
  `example.com` addresses. `tests/data/valid.xml` is a template.
* If a provider's files fail to parse, describe the structure (element
  names and nesting) in the issue rather than attaching the file.
* Every new check needs a stable code, a severity and tests for both the
  passing and the failing case.

## Development

```sh
python -m pip install -e ".[dev]"
python -m pytest
ruff check .
mypy
```

CI runs the tests on Python 3.10 to 3.14 (Linux) and 3.13 (Windows), plus
ruff, mypy in strict mode and a wheel build.

## Pull requests

Keep pull requests focused, describe the motivation, and update
`CHANGELOG.md` under "Unreleased".
