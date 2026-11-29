"""Business policy that the agent enforces."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Policy:
    """Thresholds for three-way match decisions.

    price_tolerance: allowed relative unit-price deviation from the purchase order.
    amount_limit: invoices above this amount always need a human (never auto-released).
    min_confidence: auto-release needs at least this confidence (0.5 to 1.0).
    """

    price_tolerance: float = 0.02
    amount_limit: float = 10_000.0
    min_confidence: float = 0.6

    def __post_init__(self) -> None:
        if not 0 < self.price_tolerance < 1:
            raise ValueError("price_tolerance must be between 0 and 1")
        if self.amount_limit <= 0:
            raise ValueError("amount_limit must be positive")
        if not 0.5 <= self.min_confidence <= 1.0:
            raise ValueError("min_confidence must be between 0.5 and 1.0")

    def to_dict(self) -> dict[str, float]:
        return asdict(self)
