"""Scoring against labelled data, plus two naive baselines for comparison."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Mapping

from .models import Dataset, Decision, MatchContext
from .pipeline import Record


def _rate(part: int, whole: int) -> float:
    return round(part / whole, 4) if whole else 0.0


def score(
    decisions: Mapping[str, Decision], labels: Mapping[str, tuple[str, Decision]]
) -> dict[str, object]:
    confusion = {e.value: {a.value: 0 for a in Decision} for e in Decision}
    by_scenario: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    correct = bad = bad_released = good = good_blocked = 0

    for invoice_id, (scenario, expected) in labels.items():
        actual = decisions[invoice_id]
        confusion[expected.value][actual.value] += 1
        by_scenario[scenario][0] += 1
        if actual is expected:
            correct += 1
            by_scenario[scenario][1] += 1
        if expected is Decision.RELEASE:
            good += 1
            good_blocked += actual is not Decision.RELEASE
        else:
            bad += 1
            bad_released += actual is Decision.RELEASE

    n = len(labels)
    return {
        "n": n,
        "accuracy": _rate(correct, n),
        "bad_invoices": bad,
        "bad_released": bad_released,
        "bad_release_rate": _rate(bad_released, bad),
        "good_invoices": good,
        "good_blocked": good_blocked,
        "good_block_rate": _rate(good_blocked, good),
        "confusion": confusion,
        "by_scenario": {k: {"n": v[0], "correct": v[1]} for k, v in sorted(by_scenario.items())},
    }


def override_counts(records: list[Record]) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for rec in records:
        counts.update(rec.overrides)
    return dict(sorted(counts.items()))


def baseline_release_all(dataset: Dataset) -> dict[str, Decision]:
    """Naive baseline: pay everything."""
    return {inv.invoice_id: Decision.RELEASE for inv in dataset.invoices}


def baseline_strict_match(dataset: Dataset) -> dict[str, Decision]:
    """Naive baseline: release only on an exact match, hold everything else.

    It has no amount limit and compares invoice numbers as raw strings, so it misses
    re-formatted duplicates and never returns anything.
    """
    ctx = MatchContext.from_dataset(dataset)
    seen: set[tuple[str, str]] = set()
    out: dict[str, Decision] = {}
    for inv in dataset.invoices:
        po = ctx.pos.get(inv.po_id)
        received = ctx.received.get(inv.po_id)
        key = (inv.supplier_id, inv.invoice_number)
        exact = (
            po is not None
            and received is not None
            and inv.qty_billed == received
            and abs(inv.unit_price - po.unit_price) < 1e-9
            and inv.currency == po.currency
            and key not in seen
        )
        out[inv.invoice_id] = Decision.RELEASE if exact else Decision.HOLD
        seen.add(key)
    return out
