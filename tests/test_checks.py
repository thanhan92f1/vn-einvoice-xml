from __future__ import annotations

import pytest

from vneinvoice import ERROR, WARNING, check, parse


def codes(xml: str) -> set[str]:
    return {i.code for i in check(parse(xml))}


def test_valid_invoice_has_no_issues(valid_xml: str) -> None:
    assert check(parse(valid_xml)) == []


def test_envelope_invoice_has_no_issues(envelope_xml: str) -> None:
    assert check(parse(envelope_xml)) == []


@pytest.mark.parametrize(
    ("old", "new", "code"),
    [
        ("<MST>0109109100</MST>", "<MST>0109109101</MST>", "invalid-tax-code"),
        ("<SHDon>123</SHDon>", "", "missing-field"),
        ("<NLap>2026-03-15</NLap>", "<NLap>15/03/2026</NLap>", "invalid-date"),
        ("<ThTien>750000</ThTien>", "<ThTien>760000</ThTien>", "line-amount-mismatch"),
        ("<TgTCThue>1200000</TgTCThue>", "<TgTCThue>1300000</TgTCThue>", "subtotal-mismatch"),
        ("<TThue>60000</TThue>", "<TThue>75000</TThue>", "tax-mismatch"),
        ("<TgTThue>105000</TgTThue>", "<TgTThue>100000</TgTThue>", "total-tax-mismatch"),
        ("<TgTTTBSo>1305000</TgTTTBSo>", "<TgTTTBSo>1300000</TgTTTBSo>", "total-mismatch"),
        ("<TSuat>8%</TSuat>", "<TSuat>7.5</TSuat>", "invalid-vat-rate"),
        ("<DGia>250000</DGia>", "<DGia>abc</DGia>", "bad-number"),
    ],
)
def test_errors(valid_xml: str, old: str, new: str, code: str) -> None:
    xml = valid_xml.replace(old, new, 1)
    assert xml != valid_xml
    issues = check(parse(xml))
    found = [i for i in issues if i.code == code]
    assert found, issues
    assert found[0].severity == ERROR


@pytest.mark.parametrize(
    ("old", "new", "code"),
    [
        ("<KHHDon>C26TVD</KHHDon>", "<KHHDon>C25TVD</KHHDon>", "symbol-year-mismatch"),
        ("<KHHDon>C26TVD</KHHDon>", "<KHHDon>AB123</KHHDon>", "invalid-symbol"),
        ("<KHMSHDon>1</KHMSHDon>", "<KHMSHDon>01GTKT</KHMSHDon>", "invalid-template"),
        ("<MCCQT>00AB12CD34EF56GH78IJ90KL12MN34OP56</MCCQT>", "", "missing-tax-authority-code"),
        (
            "Một triệu ba trăm linh năm nghìn đồng chẵn.",
            "Một triệu ba trăm nghìn đồng chẵn.",
            "words-mismatch",
        ),
        ("<TChat>4</TChat>", "<TChat>9</TChat>", "unknown-item-kind"),
    ],
)
def test_warnings(valid_xml: str, old: str, new: str, code: str) -> None:
    xml = valid_xml.replace(old, new, 1)
    assert xml != valid_xml
    issues = check(parse(xml))
    found = [i for i in issues if i.code == code]
    assert found, issues
    assert found[0].severity == WARNING


def test_unsigned(valid_xml: str) -> None:
    start = valid_xml.index("<DSCKS>")
    end = valid_xml.index("</DSCKS>") + len("</DSCKS>")
    assert "unsigned" in codes(valid_xml[:start] + valid_xml[end:])


def test_errors_sorted_first(valid_xml: str) -> None:
    xml = valid_xml.replace("<KHHDon>C26TVD</KHHDon>", "<KHHDon>C25TVD</KHHDon>").replace(
        "<MST>0109109100</MST>", "<MST>0109109101</MST>"
    )
    severities = [i.severity for i in check(parse(xml))]
    assert severities == sorted(severities, key=lambda s: s != ERROR)


def test_trade_discount_line_reduces_subtotal(valid_xml: str) -> None:
    discount = (
        "<HHDVu><TChat>3</TChat><STT>4</STT><THHDVu>Chiết khấu thương mại</THHDVu>"
        "<ThTien>200000</ThTien><TSuat>8%</TSuat></HHDVu></DSHHDVu>"
    )
    xml = (
        valid_xml.replace("</DSHHDVu>", discount)
        .replace("<TgTCThue>1200000</TgTCThue>", "<TgTCThue>1000000</TgTCThue>")
        .replace("<THTTLTSuat>", "<THTTLTSuat_disabled>")
        .replace("</THTTLTSuat>", "</THTTLTSuat_disabled>")
        .replace("<TgTThue>105000</TgTThue>", "<TgTThue>89000</TgTThue>")
        .replace("<TgTTTBSo>1305000</TgTTTBSo>", "<TgTTTBSo>1089000</TgTTTBSo>")
        .replace(
            "Một triệu ba trăm linh năm nghìn đồng chẵn.",
            "Một triệu không trăm tám mươi chín nghìn đồng",
        )
    )
    assert check(parse(xml)) == []


def test_line_rounding_within_one_dong(valid_xml: str) -> None:
    xml = valid_xml.replace("<SLuong>3</SLuong>", "<SLuong>3.333</SLuong>").replace(
        "<ThTien>750000</ThTien>", "<ThTien>833250</ThTien>", 1
    )
    assert "line-amount-mismatch" not in codes(xml)
