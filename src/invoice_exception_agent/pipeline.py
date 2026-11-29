"""Judge -> Evaluate -> Verify over a dataset."""

from __future__ import annotations

from dataclasses import dataclass, field

from .evaluate import Evaluator, RuleEvaluator
from .judge import Judge, RuleJudge
from .models import Dataset, Decision, MatchContext, invoice_key
from .policy import Policy
from .verify import verify


@dataclass(frozen=True)
class Record:
    invoice_id: str
    proposed: Decision
    confidence: float
    final: Decision
    reasons: tuple[str, ...]
    overrides: tuple[str, ...]
    evidence: dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict[str, object]:
        return {
            "invoice_id": self.invoice_id,
            "proposed": self.proposed.value,
            "confidence": self.confidence,
            "final": self.final.value,
            "reasons": list(self.reasons),
            "overrides": list(self.overrides),
            "evidence": self.evidence,
        }


def run(
    dataset: Dataset,
    policy: Policy | None = None,
    judge: Judge | None = None,
    evaluator: Evaluator | None = None,
) -> list[Record]:
    policy = policy or Policy()
    judge = judge or RuleJudge(policy)
    evaluator = evaluator or RuleEvaluator(policy)
    ctx = MatchContext.from_dataset(dataset)

    records: list[Record] = []
    for invoice in dataset.invoices:
        proposal = judge.judge(invoice, ctx)
        confidence = evaluator.confidence(invoice, proposal, ctx)
        verdict = verify(invoice, proposal, confidence, ctx, policy)
        reasons = verdict.overrides or proposal.reasons
        records.append(
            Record(
                invoice_id=invoice.invoice_id,
                proposed=proposal.decision,
                confidence=confidence,
                final=verdict.decision,
                reasons=tuple(r.value for r in reasons),
                overrides=tuple(r.value for r in verdict.overrides),
                evidence=proposal.evidence,
            )
        )
        ctx.seen.add(invoice_key(invoice))
    return records
