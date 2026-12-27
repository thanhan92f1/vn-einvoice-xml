"""Plain data classes for a parsed invoice."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from decimal import Decimal
from typing import Any, Optional

#: Line item kinds (TChat) defined by the XML format.
ITEM_KINDS = {
    1: "goods_or_service",
    2: "promotion",
    3: "trade_discount",
    4: "note",
}


@dataclass
class Party:
    """Seller (NBan) or buyer (NMua)."""

    name: Optional[str] = None
    tax_code: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    bank_account: Optional[str] = None
    bank_name: Optional[str] = None
    buyer_contact: Optional[str] = None
    customer_code: Optional[str] = None


@dataclass
class Item:
    """One row of DSHHDVu."""

    kind: Optional[int] = None
    line: Optional[int] = None
    code: Optional[str] = None
    name: Optional[str] = None
    unit: Optional[str] = None
    quantity: Optional[Decimal] = None
    unit_price: Optional[Decimal] = None
    discount_rate: Optional[Decimal] = None
    discount_amount: Optional[Decimal] = None
    amount: Optional[Decimal] = None
    vat_rate: Optional[str] = None


@dataclass
class TaxLine:
    """One row of the per-rate summary (THTTLTSuat/LTSuat)."""

    rate: Optional[str] = None
    taxable_amount: Optional[Decimal] = None
    tax_amount: Optional[Decimal] = None


@dataclass
class Fee:
    """Other fees (DSLPhi/LPhi)."""

    name: Optional[str] = None
    amount: Optional[Decimal] = None


@dataclass
class Invoice:
    """An e-invoice as found in the XML. Missing elements stay ``None``."""

    version: Optional[str] = None
    title: Optional[str] = None
    template: Optional[str] = None
    symbol: Optional[str] = None
    number: Optional[str] = None
    issue_date: Optional[str] = None
    currency: Optional[str] = None
    exchange_rate: Optional[Decimal] = None
    payment_method: Optional[str] = None
    provider_tax_code: Optional[str] = None
    seller: Party = field(default_factory=Party)
    buyer: Party = field(default_factory=Party)
    items: list[Item] = field(default_factory=list)
    tax_lines: list[TaxLine] = field(default_factory=list)
    fees: list[Fee] = field(default_factory=list)
    total_before_tax: Optional[Decimal] = None
    total_tax: Optional[Decimal] = None
    total_trade_discount: Optional[Decimal] = None
    total_fees: Optional[Decimal] = None
    total: Optional[Decimal] = None
    total_in_words: Optional[str] = None
    tax_authority_code: Optional[str] = None
    seller_signed: bool = False
    tax_authority_signed: bool = False
    #: Values that could not be parsed, as (XML path, raw text).
    unparsed: list[tuple[str, str]] = field(default_factory=list)

    @property
    def has_tax_authority_code(self) -> bool:
        """True for invoices issued with a tax authority code (symbol C...)."""
        return bool(self.symbol) and str(self.symbol).upper().startswith("C")

    def to_dict(self) -> dict[str, Any]:
        """JSON-friendly dictionary (Decimals become strings)."""

        def conv(v: Any) -> Any:
            if isinstance(v, Decimal):
                return str(v)
            if isinstance(v, dict):
                return {k: conv(x) for k, x in v.items()}
            if isinstance(v, (list, tuple)):
                return [conv(x) for x in v]
            return v

        result: dict[str, Any] = conv(asdict(self))
        return result
