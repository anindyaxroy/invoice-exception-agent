from invoice_exception_agent.models import (
    GoodsReceipt,
    Invoice,
    MatchContext,
    PurchaseOrder,
)


def make_ctx(
    po_price: float = 10.0,
    qty: int = 100,
    received: int | None = 100,
    currency: str = "EUR",
) -> MatchContext:
    pos = {"PO-1": PurchaseOrder("PO-1", "SUP-1", "SKU-1", qty, po_price, currency)}
    received_map = {} if received is None else {"PO-1": received}
    return MatchContext(pos=pos, received=received_map)


def make_invoice(
    qty: int = 100,
    price: float = 10.0,
    currency: str = "EUR",
    number: str = "A100001",
    po_id: str = "PO-1",
) -> Invoice:
    return Invoice("INV-1", "SUP-1", number, po_id, qty, price, currency)


__all__ = ["GoodsReceipt", "make_ctx", "make_invoice"]
