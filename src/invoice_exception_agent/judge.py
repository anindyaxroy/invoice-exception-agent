"""Judge: proposes a decision for one invoice.

The judge is a protocol so a different implementation (for example an LLM-backed one) can
replace the rule-based one. Whatever it proposes still passes through Verify.
"""

from __future__ import annotations

from typing import Protocol

from .models import Decision, Invoice, MatchContext, Proposal, Reason, invoice_key
from .policy import Policy


class Judge(Protocol):
    def judge(self, invoice: Invoice, ctx: MatchContext) -> Proposal: ...


class RuleJudge:
    """Three-way match: purchase order, goods receipt and invoice."""

    def __init__(self, policy: Policy) -> None:
        self.policy = policy

    def judge(self, invoice: Invoice, ctx: MatchContext) -> Proposal:
        po = ctx.pos.get(invoice.po_id)
        if po is None:
            return Proposal(Decision.RETURN, (Reason.UNKNOWN_PO,))
        if invoice_key(invoice) in ctx.seen:
            return Proposal(Decision.RETURN, (Reason.DUPLICATE_INVOICE,))
        if invoice.currency != po.currency:
            return Proposal(Decision.HOLD, (Reason.CURRENCY_MISMATCH,))

        received = ctx.received.get(po.po_id)
        if received is None:
            return Proposal(Decision.HOLD, (Reason.NO_GOODS_RECEIPT,))

        price_var = (
            abs(invoice.unit_price - po.unit_price) / po.unit_price if po.unit_price > 0 else 1.0
        )
        evidence = {
            "price_var": round(price_var, 6),
            "qty_billed": float(invoice.qty_billed),
            "qty_received": float(received),
            "amount": invoice.amount,
        }

        reasons: list[Reason] = []
        if invoice.qty_billed > received:
            reasons.append(Reason.QTY_EXCEEDS_RECEIPT)
        if price_var > self.policy.price_tolerance:
            reasons.append(Reason.PRICE_VARIANCE)
        if reasons:
            return Proposal(Decision.HOLD, tuple(reasons), evidence)
        return Proposal(Decision.RELEASE, (Reason.MATCHED,), evidence)
