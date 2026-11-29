from helpers import make_ctx, make_invoice

from invoice_exception_agent.judge import RuleJudge
from invoice_exception_agent.models import Decision, Reason, invoice_key, normalize_number
from invoice_exception_agent.policy import Policy

judge = RuleJudge(Policy())


def test_exact_match_is_released():
    p = judge.judge(make_invoice(), make_ctx())
    assert p.decision is Decision.RELEASE
    assert p.reasons == (Reason.MATCHED,)


def test_price_within_tolerance_is_released():
    assert judge.judge(make_invoice(price=10.15), make_ctx()).decision is Decision.RELEASE


def test_price_above_tolerance_is_held():
    p = judge.judge(make_invoice(price=10.5), make_ctx())
    assert p.decision is Decision.HOLD
    assert p.reasons == (Reason.PRICE_VARIANCE,)


def test_overbilling_is_held():
    p = judge.judge(make_invoice(qty=101), make_ctx())
    assert p.decision is Decision.HOLD
    assert Reason.QTY_EXCEEDS_RECEIPT in p.reasons


def test_billing_less_than_received_is_released():
    assert judge.judge(make_invoice(qty=60), make_ctx(received=100)).decision is Decision.RELEASE


def test_missing_goods_receipt_is_held():
    p = judge.judge(make_invoice(), make_ctx(received=None))
    assert (p.decision, p.reasons) == (Decision.HOLD, (Reason.NO_GOODS_RECEIPT,))


def test_unknown_po_is_returned():
    p = judge.judge(make_invoice(po_id="PO-404"), make_ctx())
    assert (p.decision, p.reasons) == (Decision.RETURN, (Reason.UNKNOWN_PO,))


def test_currency_mismatch_is_held():
    p = judge.judge(make_invoice(currency="USD"), make_ctx())
    assert (p.decision, p.reasons) == (Decision.HOLD, (Reason.CURRENCY_MISMATCH,))


def test_duplicate_is_returned_even_when_reformatted():
    ctx = make_ctx()
    ctx.seen.add(invoice_key(make_invoice(number="A100001")))
    p = judge.judge(make_invoice(number="a-100001 "), ctx)
    assert (p.decision, p.reasons) == (Decision.RETURN, (Reason.DUPLICATE_INVOICE,))


def test_normalize_number():
    assert normalize_number(" inv-001/A ") == "INV001A"
