from __future__ import annotations

import csv
import io
import json
from pathlib import Path

import pytest

from vneinvoice.cli import ITEM_COLUMNS, main

DATA = Path(__file__).parent / "data"
VALID = str(DATA / "valid.xml")
ENVELOPE = str(DATA / "envelope.xml")


def run(*args: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    code = main(list(args), out=out, err=err)
    return code, out.getvalue(), err.getvalue()


def test_show() -> None:
    code, out, _ = run("show", VALID)
    assert code == 0
    assert "C26TVD" in out
    assert "No. 123" in out
    assert "MST 0109109100" in out
    assert "total 1305000 VND" in out


def test_check_ok() -> None:
    code, out, _ = run("check", VALID, ENVELOPE)
    assert code == 0
    assert out.count(": OK") == 2


def test_check_failure(tmp_path: Path) -> None:
    bad = tmp_path / "bad.xml"
    bad.write_text(
        (DATA / "valid.xml").read_text(encoding="utf-8").replace(
            "<TgTTTBSo>1305000</TgTTTBSo>", "<TgTTTBSo>1300000</TgTTTBSo>"
        ),
        encoding="utf-8",
    )
    code, out, _ = run("check", str(bad))
    assert code == 1
    assert "error: total-mismatch" in out


def test_check_strict_and_json(tmp_path: Path) -> None:
    warn = tmp_path / "warn.xml"
    warn.write_text(
        (DATA / "valid.xml").read_text(encoding="utf-8").replace("C26TVD", "C25TVD"),
        encoding="utf-8",
    )
    assert run("check", str(warn))[0] == 0
    code, out, _ = run("check", "--strict", "--json", str(warn))
    assert code == 1
    report = json.loads(out)
    assert report[0]["issues"][0]["code"] == "symbol-year-mismatch"


def test_unreadable_files(tmp_path: Path) -> None:
    junk = tmp_path / "junk.xml"
    junk.write_text("<root/>", encoding="utf-8")
    code, _, err = run("check", str(junk), str(tmp_path / "missing.xml"), VALID)
    assert code == 2
    assert "no HDon element" in err
    assert "missing.xml" in err


def test_json_single_and_many() -> None:
    code, out, _ = run("json", VALID)
    assert code == 0
    doc = json.loads(out)
    assert doc["number"] == "123"
    assert doc["file"] == VALID
    code, out, _ = run("json", VALID, ENVELOPE)
    assert [d["symbol"] for d in json.loads(out)] == ["C26TVD", "K26TBH"]


def test_csv_invoices() -> None:
    code, out, _ = run("csv", VALID, ENVELOPE)
    assert code == 0
    rows = list(csv.DictReader(io.StringIO(out)))
    assert [r["number"] for r in rows] == ["123", "7"]
    assert rows[0]["total"] == "1305000"
    assert rows[0]["errors"] == "0"


def test_csv_items_to_file(tmp_path: Path) -> None:
    target = tmp_path / "items.csv"
    code, out, _ = run("csv", "--items", "-o", str(target), VALID)
    assert code == 0
    assert out == ""
    raw = target.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf"), "Excel needs a BOM to detect UTF-8"
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    assert list(rows[0].keys()) == ITEM_COLUMNS
    assert [r["code"] for r in rows] == ["VPS-2C4G", "DOMAIN-VN", ""]
    assert rows[1]["name"] == "Duy trì tên miền example.vn"


def test_usage_errors() -> None:
    with pytest.raises(SystemExit) as exc:
        run()
    assert exc.value.code == 2
    with pytest.raises(SystemExit) as exc:
        run("--version")
    assert exc.value.code == 0
