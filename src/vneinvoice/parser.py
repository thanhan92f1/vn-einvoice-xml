"""Parse e-invoice XML into :class:`~vneinvoice.model.Invoice`."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Optional, Union
from xml.etree.ElementTree import Element

from defusedxml.ElementTree import fromstring

from .model import Fee, Invoice, Item, Party, TaxLine


class InvoiceParseError(ValueError):
    """The document is not XML or contains no HDon element."""


def _local(tag: object) -> str:
    return str(tag).rsplit("}", 1)[-1]


def _child(el: Optional[Element], name: str) -> Optional[Element]:
    if el is None:
        return None
    for c in el:
        if _local(c.tag) == name:
            return c
    return None


def _children(el: Optional[Element], name: str) -> list[Element]:
    if el is None:
        return []
    return [c for c in el if _local(c.tag) == name]


def _path(el: Optional[Element], *names: str) -> Optional[Element]:
    for n in names:
        el = _child(el, n)
    return el


class _Reader:
    def __init__(self, inv: Invoice) -> None:
        self.inv = inv

    def text(self, el: Optional[Element], *names: str) -> Optional[str]:
        node = _path(el, *names)
        if node is None or node.text is None:
            return None
        value = node.text.strip()
        return value or None

    def dec(self, el: Optional[Element], *names: str) -> Optional[Decimal]:
        raw = self.text(el, *names)
        if raw is None:
            return None
        try:
            value = Decimal(raw)
        except InvalidOperation:
            self.inv.unparsed.append(("/".join(names), raw))
            return None
        if not value.is_finite():
            self.inv.unparsed.append(("/".join(names), raw))
            return None
        return value

    def integer(self, el: Optional[Element], *names: str) -> Optional[int]:
        value = self.dec(el, *names)
        if value is None:
            return None
        if value != value.to_integral_value():
            self.inv.unparsed.append(("/".join(names), str(value)))
            return None
        return int(value)

    def party(self, el: Optional[Element]) -> Party:
        return Party(
            name=self.text(el, "Ten"),
            tax_code=self.text(el, "MST"),
            address=self.text(el, "DChi"),
            phone=self.text(el, "SDThoai"),
            email=self.text(el, "DCTDTu"),
            bank_account=self.text(el, "STKNHang"),
            bank_name=self.text(el, "TNHang"),
            buyer_contact=self.text(el, "HVTNMHang"),
            customer_code=self.text(el, "MKHang"),
        )


def find_invoice_element(root: Element) -> Optional[Element]:
    """Return the HDon element: the root itself, or the first one nested in a
    transmission envelope (TDiep/DLieu/HDon) or any other wrapper."""
    for el in root.iter():
        if _local(el.tag) == "HDon":
            return el
    return None


def _has_signature(el: Optional[Element]) -> bool:
    return el is not None and any(_local(c.tag) == "Signature" for c in el.iter())


def parse(data: Union[bytes, str]) -> Invoice:
    """Parse an invoice from XML bytes or text.

    DTD, entity and external-reference tricks are rejected by
    :mod:`defusedxml`. Element namespaces are ignored, so files with or
    without a default namespace both work.
    """
    if isinstance(data, str):
        data = data.encode("utf-8")
    try:
        root = fromstring(data)
    except Exception as exc:  # defusedxml raises several exception types
        raise InvoiceParseError(f"not well-formed or unsafe XML: {exc}") from exc
    hdon = find_invoice_element(root)
    if hdon is None:
        raise InvoiceParseError("no HDon element found")
    dl = _child(hdon, "DLHDon")
    if dl is None:
        raise InvoiceParseError("HDon has no DLHDon element")

    inv = Invoice()
    r = _Reader(inv)
    tt = _child(dl, "TTChung")
    inv.version = r.text(tt, "PBan")
    inv.title = r.text(tt, "THDon")
    inv.template = r.text(tt, "KHMSHDon")
    inv.symbol = r.text(tt, "KHHDon")
    inv.number = r.text(tt, "SHDon")
    inv.issue_date = r.text(tt, "NLap")
    inv.currency = r.text(tt, "DVTTe")
    inv.exchange_rate = r.dec(tt, "TGia")
    inv.payment_method = r.text(tt, "HTTToan")
    inv.provider_tax_code = r.text(tt, "MSTTCGP")

    nd = _child(dl, "NDHDon")
    inv.seller = r.party(_child(nd, "NBan"))
    inv.buyer = r.party(_child(nd, "NMua"))

    for it in _children(_child(nd, "DSHHDVu"), "HHDVu"):
        inv.items.append(
            Item(
                kind=r.integer(it, "TChat"),
                line=r.integer(it, "STT"),
                code=r.text(it, "MHHDVu"),
                name=r.text(it, "THHDVu"),
                unit=r.text(it, "DVTinh"),
                quantity=r.dec(it, "SLuong"),
                unit_price=r.dec(it, "DGia"),
                discount_rate=r.dec(it, "TLCKhau"),
                discount_amount=r.dec(it, "STCKhau"),
                amount=r.dec(it, "ThTien"),
                vat_rate=r.text(it, "TSuat"),
            )
        )

    tto = _child(nd, "TToan")
    for ls in _children(_child(tto, "THTTLTSuat"), "LTSuat"):
        inv.tax_lines.append(
            TaxLine(
                rate=r.text(ls, "TSuat"),
                taxable_amount=r.dec(ls, "ThTien"),
                tax_amount=r.dec(ls, "TThue"),
            )
        )
    for lp in _children(_child(tto, "DSLPhi"), "LPhi"):
        inv.fees.append(Fee(name=r.text(lp, "TLPhi"), amount=r.dec(lp, "TPhi")))
    inv.total_before_tax = r.dec(tto, "TgTCThue")
    inv.total_tax = r.dec(tto, "TgTThue")
    inv.total_trade_discount = r.dec(tto, "TTCKTMai")
    inv.total_fees = r.dec(tto, "TgTPhi")
    inv.total = r.dec(tto, "TgTTTBSo")
    inv.total_in_words = r.text(tto, "TgTTTBChu")

    inv.tax_authority_code = r.text(hdon, "MCCQT")
    dscks = _child(hdon, "DSCKS")
    inv.seller_signed = _has_signature(_child(dscks, "NBan"))
    inv.tax_authority_signed = _has_signature(_child(dscks, "CQT"))
    return inv


def parse_file(path: Union[str, Path]) -> Invoice:
    """Read and parse an invoice file."""
    return parse(Path(path).read_bytes())
