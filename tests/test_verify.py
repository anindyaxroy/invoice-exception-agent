"""Verify must hold even when the judge is wrong, so these tests feed it bad proposals."""

import pytest
from helpers import make_ctx, make_invoice

from invoice_exception_agent.evaluate import RuleEvaluator
from invoice_exception_agent.models import Decision, Proposal, Reason, invoice_key
from invoice_exception_agent.policy import Policy
from invoice_exception_agent.verify import verify

policy = Policy()
release = Proposal(Decision.RELEASE, (Reason.MATCHED,), {"price_var": 0.0})


def test_clean_release_passes_through():
    v = verify(make_invoice(), release, 1.0, make_ctx(), policy)
    assert v.decision is Decision.RELEASE and v.overrides == ()


def test_no_release_without_goods_receipt():
    v = verify(make_invoice(), release, 1.0, make_ctx(received=None), policy)
    assert v.decision is Decision.HOLD
    assert v.overrides == (Reason.NO_GOODS_RECEIPT,)


def test_no_release_when_overbilled():
    v = verify(make_invoice(qty=150), release, 1.0, make_ctx(received=100), policy)
    assert (v.decision, v.overrides) == (Decision.HOLD, (Reason.QTY_EXCEEDS_RECEIPT,))


def test_unknown_po_is_returned_not_just_held():
    v = verify(make_invoice(po_id="PO-404"), release, 1.0, make_ctx(), policy)
    assert (v.decision, v.overrides) == (Decision.RETURN, (Reason.UNKNOWN_PO,))


def test_duplicate_is_returned():
    ctx = make_ctx()
    invoice = make_invoice()
    ctx.seen.add(invoice_key(invoice))
    assert verify(invoice, release, 1.0, ctx, policy).decision is Decision.RETURN


def test_amount_over_limit_needs_a_human():
    ctx = make_ctx(po_price=500.0, qty=100, received=100)
    v = verify(make_invoice(qty=100, price=500.0), release, 1.0, ctx, policy)
    assert (v.decision, v.overrides) == (Decision.HOLD, (Reason.AMOUNT_OVER_LIMIT,))


def test_low_confidence_blocks_auto_release():
    v = verify(make_invoice(), release, 0.55, make_ctx(), policy)
    assert (v.decision, v.overrides) == (Decision.HOLD, (Reason.LOW_CONFIDENCE,))


def test_most_severe_override_wins():
    v = verify(make_invoice(po_id="PO-404", qty=1000), release, 0.5, make_ctx(), policy)
    assert v.decision is Decision.RETURN
    assert Reason.LOW_CONFIDENCE in v.overrides


@pytest.mark.parametrize("decision", [Decision.HOLD, Decision.RETURN])
def test_verify_never_upgrades_a_decision(decision):
    proposal = Proposal(decision, (Reason.PRICE_VARIANCE,))
    v = verify(make_invoice(), proposal, 1.0, make_ctx(), policy)
    assert v.decision is decision and v.overrides == ()


def test_no_release_with_currency_mismatch_or_price_variance():
    v = verify(make_invoice(currency="USD"), release, 1.0, make_ctx(), policy)
    assert (v.decision, v.overrides) == (Decision.HOLD, (Reason.CURRENCY_MISMATCH,))
    v = verify(make_invoice(price=11.0), release, 1.0, make_ctx(), policy)
    assert (v.decision, v.overrides) == (Decision.HOLD, (Reason.PRICE_VARIANCE,))


def test_confidence_drops_near_the_tolerance_edge():
    ev = RuleEvaluator(policy)
    ctx = make_ctx()
    assert ev.confidence(make_invoice(), release, ctx) == 1.0
    assert ev.confidence(make_invoice(price=10.195), release, ctx) < policy.min_confidence


def test_confidence_ignores_the_judges_own_evidence():
    ev = RuleEvaluator(policy)
    lying = Proposal(Decision.RELEASE, (Reason.MATCHED,), {"price_var": 0.0})
    assert ev.confidence(make_invoice(price=10.195), lying, make_ctx()) < policy.min_confidence
