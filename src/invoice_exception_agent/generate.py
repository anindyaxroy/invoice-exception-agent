"""Seeded synthetic procure-to-pay data with known exceptions.

Every invoice gets a scenario and an expected decision. The expected decision follows the
policy documented in the README, so results on this data validate the implementation. They
are not a claim about real-world accuracy.
"""

from __future__ import annotations

import random

from .models import Dataset, Decision, GoodsReceipt, Invoice, PurchaseOrder
from .policy import Policy

# scenario -> (weight, expected decision)
SCENARIOS: dict[str, tuple[int, Decision]] = {
    "clean": (40, Decision.RELEASE),
    "small_price_variance": (12, Decision.RELEASE),
    "partial_receipt": (8, Decision.RELEASE),
    "high_value": (4, Decision.HOLD),
    "borderline_price": (4, Decision.HOLD),
    "price_variance": (8, Decision.HOLD),
    "qty_over_receipt": (8, Decision.HOLD),
    "no_receipt": (6, Decision.HOLD),
    "currency_mismatch": (2, Decision.HOLD),
    "duplicate": (3, Decision.RETURN),
    "duplicate_variant": (2, Decision.RETURN),
    "unknown_po": (3, Decision.RETURN),
}

_DUPLICABLE = {"clean", "small_price_variance", "partial_receipt"}
_CURRENCIES = ["EUR", "USD", "GBP"]


def _split(total: int, rng: random.Random) -> list[int]:
    """Split a received quantity into 1 to 3 goods receipts."""
    parts = min(rng.randint(1, 3), total)
    cuts = sorted(rng.sample(range(1, total), parts - 1)) if parts > 1 else []
    bounds = [0, *cuts, total]
    return [b - a for a, b in zip(bounds, bounds[1:], strict=False)]


def _variant(number: str, rng: random.Random) -> str:
    """Re-format an invoice number the way a sloppy sender might."""
    style = rng.randint(0, 2)
    if style == 0:
        return number.lower()
    if style == 1:
        return number + " "
    return number[0] + "-" + number[1:]


def generate(seed: int = 42, n: int = 500, policy: Policy | None = None) -> Dataset:
    policy = policy or Policy()
    if not 0.55 <= policy.min_confidence <= 0.8:
        raise ValueError("generate() supports min_confidence between 0.55 and 0.8")
    if n < 1:
        raise ValueError("n must be at least 1")

    tol = policy.price_tolerance
    margin_needed = 2 * policy.min_confidence - 1  # relative distance from the tolerance edge
    review_edge = tol * (1 - margin_needed)  # above this price variance, auto-release is blocked

    rng = random.Random(seed)
    names = list(SCENARIOS)
    weights = [SCENARIOS[name][0] for name in names]

    pos: list[PurchaseOrder] = []
    grs: list[GoodsReceipt] = []
    invoices: list[Invoice] = []
    labels: dict[str, tuple[str, Decision]] = {}
    originals: list[Invoice] = []

    for i in range(1, n + 1):
        scenario = rng.choices(names, weights)[0]
        if scenario.startswith("duplicate") and not originals:
            scenario = "clean"
        invoice_id = f"INV-{i:06d}"
        expected = SCENARIOS[scenario][1]

        if scenario.startswith("duplicate"):
            orig = rng.choice(originals)
            number = orig.invoice_number if scenario == "duplicate" else _variant(
                orig.invoice_number, rng
            )
            invoices.append(
                Invoice(
                    invoice_id, orig.supplier_id, number, orig.po_id,
                    orig.qty_billed, orig.unit_price, orig.currency,
                )
            )
            labels[invoice_id] = (scenario, expected)
            continue

        supplier = f"SUP-{rng.randint(1, 40):03d}"
        currency = rng.choices(_CURRENCIES, [8, 1, 1])[0]
        price = round(rng.uniform(2, 400), 2)
        if scenario == "high_value":
            qty = int(policy.amount_limit / price) + 1 + rng.randint(0, 50)
        else:
            cap = max(1, int(0.8 * policy.amount_limit / (price * 1.11)))
            qty = rng.randint(1, min(200, cap))
            if scenario == "partial_receipt":
                qty = max(qty, 2)

        po_id = f"PO-{i:06d}"
        number = f"{rng.choice('ABC')}{100000 + i}"
        pos.append(PurchaseOrder(po_id, supplier, f"SKU-{rng.randint(1, 300):04d}", qty, price, currency))

        received: int | None = qty
        billed = qty
        inv_price = price
        inv_currency = currency
        inv_po = po_id

        if scenario == "small_price_variance":
            var = rng.uniform(0.05, 0.8) * review_edge
            inv_price = round(price * (1 + rng.choice([-1, 1]) * var), 4)
        elif scenario == "borderline_price":
            var = rng.uniform(review_edge + 0.05 * tol, 0.99 * tol)
            inv_price = round(price * (1 + rng.choice([-1, 1]) * var), 4)
        elif scenario == "price_variance":
            var = rng.uniform(1.5, 5) * tol
            inv_price = round(price * (1 + rng.choice([-1, 1]) * var), 4)
        elif scenario == "partial_receipt":
            received = rng.randint(1, qty - 1)
            billed = received
        elif scenario == "qty_over_receipt":
            billed = qty + rng.randint(1, max(1, qty // 5))
        elif scenario == "no_receipt":
            received = None
        elif scenario == "currency_mismatch":
            inv_currency = rng.choice([c for c in _CURRENCIES if c != currency])
        elif scenario == "unknown_po":
            pos.pop()
            inv_po = f"PO-X{i:06d}"
            received = None

        if received is not None:
            for k, part in enumerate(_split(received, rng), start=1):
                grs.append(GoodsReceipt(f"GR-{i:06d}-{k}", po_id, part))

        invoice = Invoice(invoice_id, supplier, number, inv_po, billed, inv_price, inv_currency)
        invoices.append(invoice)
        labels[invoice_id] = (scenario, expected)
        if scenario in _DUPLICABLE:
            originals.append(invoice)

    meta: dict[str, object] = {"seed": seed, "n": n, **policy.to_dict()}
    return Dataset(pos, grs, invoices, labels, meta)
