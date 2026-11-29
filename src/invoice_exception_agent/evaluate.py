"""Evaluate: scores how safe a proposal is.

Confidence is 0.5 plus half of the smallest relative distance to a decision boundary. A
price variance right at the tolerance edge gives about 0.5, an exact match gives 1.0.

The score is computed from the reference data, not from the evidence the judge attached,
so a judge cannot raise its own confidence.
"""

from __future__ import annotations

from typing import Protocol

from .models import Decision, Invoice, MatchContext, Proposal, Reason
from .policy import Policy


class Evaluator(Protocol):
    def confidence(self, invoice: Invoice, proposal: Proposal, ctx: MatchContext) -> float: ...


class RuleEvaluator:
    def __init__(self, policy: Policy) -> None:
        self.policy = policy

    def confidence(self, invoice: Invoice, proposal: Proposal, ctx: MatchContext) -> float:
        margin = 1.0
        price_matters = (
            proposal.decision is Decision.RELEASE or Reason.PRICE_VARIANCE in proposal.reasons
        )
        po = ctx.pos.get(invoice.po_id)
        if price_matters and po is not None and po.unit_price > 0:
            tol = self.policy.price_tolerance
            price_var = abs(invoice.unit_price - po.unit_price) / po.unit_price
            margin = min(1.0, abs(price_var - tol) / tol)
        return round(0.5 + 0.5 * margin, 4)
