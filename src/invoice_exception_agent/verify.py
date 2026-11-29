"""Verify: hard invariants that run after the judge, independent of how it decided.

Verify only makes a decision stricter (release -> hold -> return). It never upgrades one.
It re-derives the facts it needs from the reference data instead of trusting the proposal,
so a faulty or manipulated judge cannot release an invoice that breaks an invariant.
"""

from __future__ import annotations

from dataclasses import dataclass

from .models import Decision, Invoice, MatchContext, Proposal, Reason, invoice_key
from .policy import Policy


@dataclass(frozen=True)
class Verdict:
    decision: Decision
    overrides: tuple[Reason, ...] = ()


def verify(
    invoice: Invoice,
    proposal: Proposal,
    confidence: float,
    ctx: MatchContext,
    policy: Policy,
) -> Verdict:
    if proposal.decision is not Decision.RELEASE:
        return Verdict(proposal.decision)

    triggered: list[tuple[Decision, Reason]] = []

    po = ctx.pos.get(invoice.po_id)
    if po is None:
        triggered.append((Decision.RETURN, Reason.UNKNOWN_PO))
    if invoice_key(invoice) in ctx.seen:
        triggered.append((Decision.RETURN, Reason.DUPLICATE_INVOICE))
    if po is not None:
        if invoice.currency != po.currency:
            triggered.append((Decision.HOLD, Reason.CURRENCY_MISMATCH))
        price_var = (
            abs(invoice.unit_price - po.unit_price) / po.unit_price if po.unit_price > 0 else 1.0
        )
        if price_var > policy.price_tolerance:
            triggered.append((Decision.HOLD, Reason.PRICE_VARIANCE))
        received = ctx.received.get(invoice.po_id)
        if received is None:
            triggered.append((Decision.HOLD, Reason.NO_GOODS_RECEIPT))
        elif invoice.qty_billed > received:
            triggered.append((Decision.HOLD, Reason.QTY_EXCEEDS_RECEIPT))
    if invoice.amount > policy.amount_limit:
        triggered.append((Decision.HOLD, Reason.AMOUNT_OVER_LIMIT))
    if confidence < policy.min_confidence:
        triggered.append((Decision.HOLD, Reason.LOW_CONFIDENCE))

    if not triggered:
        return Verdict(Decision.RELEASE)
    final = max((d for d, _ in triggered), key=lambda d: d.severity)
    return Verdict(final, tuple(r for _, r in triggered))
