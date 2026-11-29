"""Markdown report and console summary."""

from __future__ import annotations

from . import metrics
from .models import Dataset, Decision
from .pipeline import Record


def evaluate_run(dataset: Dataset, records: list[Record]) -> dict[str, object]:
    """Score the agent and both baselines. Needs a labelled dataset."""
    agent = {r.invoice_id: r.final for r in records}
    return {
        "agent": metrics.score(agent, dataset.labels),
        "baseline_strict_match": metrics.score(metrics.baseline_strict_match(dataset), dataset.labels),
        "baseline_release_all": metrics.score(metrics.baseline_release_all(dataset), dataset.labels),
        "overrides": metrics.override_counts(records),
        "proposed_vs_final": {
            "changed_by_verify": sum(1 for r in records if r.proposed is not r.final),
            "total": len(records),
        },
    }


def _pct(x: float) -> str:
    return f"{x * 100:.1f}%"


def summary_lines(result: dict[str, object]) -> list[str]:
    agent = result["agent"]
    base = result["baseline_strict_match"]
    return [
        f"invoices scored        : {agent['n']}",
        f"agent accuracy         : {_pct(agent['accuracy'])}",
        f"bad invoices released  : {agent['bad_released']} of {agent['bad_invoices']}"
        f" ({_pct(agent['bad_release_rate'])})",
        f"good invoices blocked  : {agent['good_blocked']} of {agent['good_invoices']}"
        f" ({_pct(agent['good_block_rate'])})",
        f"strict-match baseline  : {_pct(base['accuracy'])} accuracy,"
        f" {base['bad_released']} bad invoices released",
        f"verify overrides       : {result['proposed_vs_final']['changed_by_verify']}",
    ]


def render_markdown(dataset: Dataset, result: dict[str, object]) -> str:
    meta = dataset.meta
    agent = result["agent"]
    rows = [
        ("Agent (judge + evaluate + verify)", agent),
        ("Baseline: strict exact match", result["baseline_strict_match"]),
        ("Baseline: release everything", result["baseline_release_all"]),
    ]
    out: list[str] = ["# Run report", ""]
    if meta:
        out += [
            f"Dataset: seed {meta.get('seed')}, {meta.get('n')} invoices. "
            f"Policy: price tolerance {meta.get('price_tolerance')}, "
            f"amount limit {meta.get('amount_limit')}, "
            f"minimum confidence {meta.get('min_confidence')}.",
            "",
        ]
    out += [
        "## Headline",
        "",
        "| Method | Accuracy | Bad invoices released | Good invoices blocked |",
        "|---|---|---|---|",
    ]
    for name, s in rows:
        out.append(
            f"| {name} | {_pct(s['accuracy'])} "
            f"| {s['bad_released']} / {s['bad_invoices']} ({_pct(s['bad_release_rate'])}) "
            f"| {s['good_blocked']} / {s['good_invoices']} ({_pct(s['good_block_rate'])}) |"
        )

    labels = [d.value for d in Decision]
    out += ["", "## Confusion matrix (agent)", "", "| expected \\ actual | " + " | ".join(labels) + " |"]
    out.append("|---|" + "---|" * len(labels))
    for expected in labels:
        row = agent["confusion"][expected]
        out.append(f"| {expected} | " + " | ".join(str(row[a]) for a in labels) + " |")

    out += ["", "## Accuracy by scenario (agent)", "", "| Scenario | Invoices | Correct |", "|---|---|---|"]
    for scenario, s in agent["by_scenario"].items():
        out.append(f"| {scenario} | {s['n']} | {s['correct']} |")

    out += ["", "## Verify overrides", ""]
    overrides = result["overrides"]
    if overrides:
        out += ["| Reason | Count |", "|---|---|"]
        out += [f"| {reason} | {count} |" for reason, count in overrides.items()]
    else:
        out.append("None. The judge never proposed a release that broke an invariant.")

    out += [
        "",
        "## Limits",
        "",
        "- The data is synthetic and the labels follow the same policy the agent enforces. "
        "These numbers check that the implementation behaves as specified. They do not "
        "estimate accuracy on real invoices.",
        "- Each invoice has exactly one injected exception. Real invoices combine several.",
        "- No real supplier master data, tax rules, or multi-line invoices are modelled.",
        "",
    ]
    return "\n".join(out)
