from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest

from vneinvoice import InvoiceParseError, parse, parse_file

DATA = Path(__file__).parent / "data"


def test_parse_valid(valid_xml: str) -> None:
    inv = parse(valid_xml)
    assert inv.version == "2.1.0"
    assert inv.template == "1"
    assert inv.symbol == "C26TVD"
    assert inv.number == "123"
    assert inv.issue_date == "2026-03-15"
    assert inv.currency == "VND"
    assert inv.exchange_rate == Decimal(1)
    assert inv.payment_method == "TM/CK"
    assert inv.seller.name == "CÔNG TY TNHH DỊCH VỤ ĐÁM MÂY VÍ DỤ"
    assert inv.seller.tax_code == "0109109100"
    assert inv.seller.email == "billing@example.com"
    assert inv.buyer.customer_code == "KH001"
    assert inv.buyer.buyer_contact == "Nguyễn Văn Mẫu"
    assert len(inv.items) == 3
    first = inv.items[0]
    assert (first.kind, first.line, first.code) == (1, 1, "VPS-2C4G")
    assert first.quantity == 3
    assert first.unit_price == Decimal(250000)
    assert first.amount == Decimal(750000)
    assert first.vat_rate == "8%"
    assert inv.items[2].kind == 4
    assert inv.items[2].amount is None
    assert [(t.rate, t.tax_amount) for t in inv.tax_lines] == [
        ("8%", Decimal(60000)),
        ("10%", Decimal(45000)),
    ]
    assert inv.total_before_tax == Decimal(1200000)
    assert inv.total_tax == Decimal(105000)
    assert inv.total == Decimal(1305000)
    assert inv.total_in_words is not None
    assert inv.tax_authority_code == "00AB12CD34EF56GH78IJ90KL12MN34OP56"
    assert inv.has_tax_authority_code
    assert inv.seller_signed
    assert inv.tax_authority_signed
    assert inv.unparsed == []


def test_parse_envelope_with_namespace(envelope_xml: str) -> None:
    inv = parse(envelope_xml.encode("utf-8"))
    assert inv.symbol == "K26TBH"
    assert not inv.has_tax_authority_code
    assert inv.currency == "USD"
    assert inv.exchange_rate == Decimal(25000)
    assert inv.items[0].quantity == Decimal("2.5")
    assert inv.buyer.name is None
    assert inv.buyer.buyer_contact == "Khách lẻ"
    assert inv.seller_signed
    assert not inv.tax_authority_signed


def test_parse_file() -> None:
    assert parse_file(DATA / "valid.xml").number == "123"


def test_bad_numbers_are_recorded(valid_xml: str) -> None:
    inv = parse(valid_xml.replace("<DGia>250000</DGia>", "<DGia>2,5O0</DGia>"))
    assert inv.items[0].unit_price is None
    assert inv.unparsed == [("DGia", "2,5O0")]
    inv = parse(valid_xml.replace("<STT>1</STT>", "<STT>1.5</STT>"))
    assert inv.items[0].line is None
    assert inv.unparsed == [("STT", "1.5")]
    inv = parse(valid_xml.replace("<TgTThue>105000</TgTThue>", "<TgTThue>NaN</TgTThue>"))
    assert inv.total_tax is None


def test_empty_elements_are_none(valid_xml: str) -> None:
    inv = parse(valid_xml.replace("<MKHang>KH001</MKHang>", "<MKHang>   </MKHang>"))
    assert inv.buyer.customer_code is None


@pytest.mark.parametrize(
    "doc",
    [
        "not xml",
        "<root><other/></root>",
        "<HDon><MCCQT>x</MCCQT></HDon>",
    ],
)
def test_rejects_non_invoices(doc: str) -> None:
    with pytest.raises(InvoiceParseError):
        parse(doc)


def test_rejects_entity_expansion() -> None:
    bomb = (
        '<?xml version="1.0"?><!DOCTYPE HDon [<!ENTITY a "aaaaaaaaaa">'
        '<!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;&a;&a;">]>'
        "<HDon><DLHDon><TTChung><SHDon>&b;</SHDon></TTChung></DLHDon></HDon>"
    )
    with pytest.raises(InvoiceParseError, match="unsafe"):
        parse(bomb)


def test_to_dict_is_json_friendly(valid_xml: str) -> None:
    import json

    d = parse(valid_xml).to_dict()
    text = json.dumps(d, ensure_ascii=False)
    assert '"total": "1305000"' in text
    assert d["seller"]["tax_code"] == "0109109100"
    assert d["items"][0]["quantity"] == "3"
