"""Command line interface: generate, run, demo."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .generate import generate
from .io import read_dataset, write_dataset
from .models import Dataset
from .pipeline import Record, run
from .policy import Policy
from .report import evaluate_run, render_markdown, summary_lines


def _add_policy_args(p: argparse.ArgumentParser) -> None:
    d = Policy()
    p.add_argument("--price-tolerance", type=float, default=d.price_tolerance,
                   help="allowed relative unit-price deviation (default: %(default)s)")
    p.add_argument("--amount-limit", type=float, default=d.amount_limit,
                   help="invoices above this amount always go to a human (default: %(default)s)")
    p.add_argument("--min-confidence", type=float, default=d.min_confidence,
                   help="minimum confidence for auto-release (default: %(default)s)")


def _policy(args: argparse.Namespace) -> Policy:
    return Policy(args.price_tolerance, args.amount_limit, args.min_confidence)


def _write_results(dataset: Dataset, records: list[Record], out: Path) -> list[str]:
    out.mkdir(parents=True, exist_ok=True)
    with (out / "decisions.jsonl").open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec.to_dict(), sort_keys=True) + "\n")
    lines = [f"decisions written to {out / 'decisions.jsonl'}"]
    if dataset.labels:
        result = evaluate_run(dataset, records)
        (out / "metrics.json").write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        (out / "report.md").write_text(render_markdown(dataset, result), encoding="utf-8")
        lines += summary_lines(result)
        lines.append(f"report written to {out / 'report.md'}")
    else:
        lines.append("no labels.csv found, so no metrics were computed")
    return lines


def _cmd_generate(args: argparse.Namespace) -> list[str]:
    dataset = generate(args.seed, args.n, _policy(args))
    write_dataset(dataset, Path(args.out))
    return [f"wrote {len(dataset.invoices)} invoices to {args.out}"]


def _cmd_run(args: argparse.Namespace) -> list[str]:
    dataset = read_dataset(Path(args.data))
    return _write_results(dataset, run(dataset, _policy(args)), Path(args.out))


def _cmd_demo(args: argparse.Namespace) -> list[str]:
    policy = _policy(args)
    out = Path(args.out)
    dataset = generate(args.seed, args.n, policy)
    write_dataset(dataset, out / "data")
    return _write_results(dataset, run(dataset, policy), out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="invoice-agent",
        description="Decide release, hold or return for invoices that fail three-way match.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    g = sub.add_parser("generate", help="write a seeded synthetic dataset")
    g.add_argument("--seed", type=int, default=42)
    g.add_argument("--n", type=int, default=500, help="number of invoices")
    g.add_argument("--out", default="data")
    _add_policy_args(g)
    g.set_defaults(func=_cmd_generate)

    r = sub.add_parser("run", help="run the agent on a dataset directory")
    r.add_argument("--data", default="data")
    r.add_argument("--out", default="out")
    _add_policy_args(r)
    r.set_defaults(func=_cmd_run)

    d = sub.add_parser("demo", help="generate data, run the agent and write a report")
    d.add_argument("--seed", type=int, default=42)
    d.add_argument("--n", type=int, default=500)
    d.add_argument("--out", default="demo")
    _add_policy_args(d)
    d.set_defaults(func=_cmd_demo)

    args = parser.parse_args(argv)
    try:
        lines = args.func(args)
    except (ValueError, FileNotFoundError) as exc:
        parser.exit(2, f"error: {exc}\n")
    print("\n".join(lines))
    return 0
