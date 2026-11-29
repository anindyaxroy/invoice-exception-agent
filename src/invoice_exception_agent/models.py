"""Core data model: documents, decisions and the matching context."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum


class Decision(str, Enum):
    RELEASE = "release"
    HOLD = "hold"
    RETURN = "return"

    @property
    def severity(self) -> int:
        return _SEVERITY[self]


_SEVERITY = {Decision.RELEASE: 0, Decision.HOLD: 1, Decision.RETURN: 2}


class Reason(str, Enum):
    MATCHED = "MATCHED"
    UNKNOWN_PO = "UNKNOWN_PO"
    DUPLICATE_INVOICE = "DUPLICATE_INVOICE"
    CURRENCY_MISMATCH = "CURRENCY_MISMATCH"
    NO_GOODS_RECEIPT = "NO_GOODS_RECEIPT"
    QTY_EXCEEDS_RECEIPT = "QTY_EXCEEDS_RECEIPT"
    PRICE_VARIANCE = "PRICE_VARIANCE"
    AMOUNT_OVER_LIMIT = "AMOUNT_OVER_LIMIT"
    LOW_CONFIDENCE = "LOW_CONFIDENCE"


@dataclass(frozen=True)
class PurchaseOrder:
    po_id: str
    supplier_id: str
    sku: str
    qty_ordered: int
    unit_price: float
    currency: str


@dataclass(frozen=True)
class GoodsReceipt:
    gr_id: str
    po_id: str
    qty_received: int


@dataclass(frozen=True)
class Invoice:
    invoice_id: str
    supplier_id: str
    invoice_number: str
    po_id: str
    qty_billed: int
    unit_price: float
    currency: str

    @property
    def amount(self) -> float:
        return round(self.qty_billed * self.unit_price, 2)


@dataclass(frozen=True)
class Proposal:
    """What the judge suggests, with the evidence it used."""

    decision: Decision
    reasons: tuple[Reason, ...]
    evidence: dict[str, float] = field(default_factory=dict)


@dataclass
class Dataset:
    purchase_orders: list[PurchaseOrder]
    goods_receipts: list[GoodsReceipt]
    invoices: list[Invoice]
    labels: dict[str, tuple[str, Decision]] = field(default_factory=dict)
    meta: dict[str, object] = field(default_factory=dict)


def normalize_number(number: str) -> str:
    """Canonical form of an invoice number, so 'inv-001 ' equals 'INV001'."""
    return re.sub(r"[^A-Z0-9]", "", number.upper())


def invoice_key(invoice: Invoice) -> tuple[str, str]:
    return (invoice.supplier_id, normalize_number(invoice.invoice_number))


@dataclass
class MatchContext:
    """Reference data plus the invoices already seen in this run."""

    pos: dict[str, PurchaseOrder]
    received: dict[str, int]
    seen: set[tuple[str, str]] = field(default_factory=set)

    @classmethod
    def from_dataset(cls, dataset: Dataset) -> MatchContext:
        received: dict[str, int] = {}
        for gr in dataset.goods_receipts:
            received[gr.po_id] = received.get(gr.po_id, 0) + gr.qty_received
        return cls(pos={po.po_id: po for po in dataset.purchase_orders}, received=received)
