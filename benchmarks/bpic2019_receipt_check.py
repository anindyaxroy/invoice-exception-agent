#!/usr/bin/env python3
"""Goods-receipt check on the BPI Challenge 2019 log (purchase-order handling).

Usage:  python bpic2019_receipt_check.py PATH_TO_LOG [--out receipt_check.md]

For every 'Record Invoice Receipt' event it asks: had a goods receipt already been recorded
earlier in the same case (net of cancelled receipts)? That is the rule "no goods receipt, hold"
from invoice-exception-agent. Each invoice receipt falls in one class:

  A  goods receipt exists before the invoice          -> the agent's receipt rule passes
  B  no goods receipt, but a service entry sheet does -> the agent would hold, probably wrongly
  C  no goods receipt and no service entry sheet      -> the agent would hold

This describes how often the rule applies and what the real process did next. The log has no
label saying which invoices should have been held, so it does not measure accuracy.
Event order inside a case is taken from the file. Standard library only; reads .xes, .xes.gz, .zip.
"""

from __future__ import annotations

import argparse
import gzip
import io
import statistics
import sys
import zipfile
from bisect import bisect_right
from collections import Counter
from datetime import datetime
from pathlib import Path
from xml.etree import ElementTree as ET

RGR, CGR = "Record Goods Receipt", "Cancel Goods Receipt"
SES, RIR = "Record Service Entry Sheet", "Record Invoice Receipt"
CLR, RPB = "Clear Invoice", "Remove Payment Block"
ATTR_TAGS = {"string", "int", "float", "date", "boolean", "id"}


def open_log(path: Path):
    if path.suffix == ".gz":
        return gzip.open(path, "rb")
    if path.suffix == ".zip":
        zf = zipfile.ZipFile(path)
        names = [n for n in zf.namelist() if n.lower().endswith(".xes")]
        if not names:
            sys.exit("no .xes file inside the zip")
        return io.BufferedReader(zf.open(names[0]))
    return open(path, "rb")


def parse_ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


class Bucket:
    def __init__(self) -> None:
        self.c: Counter[str] = Counter()
        self.gr_lags: list[float] = []


def analyze_case(attrs: dict[str, str], events: list[tuple[str, datetime]],
                 stats: dict[tuple[str, str], Bucket], meta: dict) -> None:
    net = ses = 0
    net_at, ses_at = [], []
    rgr, clr, blk, rirs = [], [], [], []
    prev = None
    out_of_order = False
    for i, (act, ts) in enumerate(events):
        net_at.append(net)
        ses_at.append(ses)
        if act == RGR:
            net += 1
            rgr.append(i)
        elif act == CGR:
            net = max(0, net - 1)
        elif act == SES:
            ses += 1
        elif act == RIR:
            rirs.append(i)
        elif act == CLR:
            clr.append(i)
        elif act == RPB:
            blk.append(i)
        meta["years"][ts.year] += 1
        if ts.year < 2017 and len(meta["early"]) < 5:
            meta["early"].append((attrs.get("concept:name", "?"), act, ts.isoformat()))
        if prev is not None and ts < prev:
            out_of_order = True
        prev = ts
    meta["non_monotonic"] += out_of_order

    cleared_without_receipt = any(net_at[j] == 0 and ses_at[j] == 0 for j in clr)
    keys = [("all", "ALL"), ("Item Category", attrs.get("Item Category", "?")),
            ("Item Type", attrs.get("Item Type", "?"))]
    for key in keys:
        b = stats.setdefault(key, Bucket())
        b.c["cases"] += 1
        b.c["cases_with_rir"] += bool(rirs)
        b.c["cleared_cases"] += bool(clr)
        b.c["cleared_without_receipt_cases"] += cleared_without_receipt
        for i in rirs:
            b.c["rir"] += 1
            cls = "A" if net_at[i] > 0 else ("B" if ses_at[i] > 0 else "C")
            b.c[cls] += 1
            if cls == "C":
                k = bisect_right(rgr, i)
                if k < len(rgr):
                    b.c["C_later_gr"] += 1
                    b.gr_lags.append((events[rgr[k]][1] - events[i][1]).total_seconds() / 86400)
                b.c["C_later_clear"] += bisect_right(clr, i) < len(clr)
                b.c["C_later_block_removed"] += bisect_right(blk, i) < len(blk)


def collect(path: Path):
    stats: dict[tuple[str, str], Bucket] = {}
    meta = {"years": Counter(), "early": [], "non_monotonic": 0, "cases": 0, "events": 0}
    attrs: dict[str, str] = {}
    events: list[tuple[str, datetime]] = []
    cur: dict[str, str] = {}
    in_trace = in_event = False
    root = None
    with open_log(path) as fh:
        for ev, elem in ET.iterparse(fh, events=("start", "end")):
            tag = elem.tag.rsplit("}", 1)[-1]
            if ev == "start":
                root = root if root is not None else elem
                if tag == "trace":
                    in_trace, attrs, events = True, {}, []
                elif tag == "event":
                    in_event, cur = True, {}
                continue
            if tag in ATTR_TAGS and in_trace:
                key, val = elem.get("key", ""), elem.get("value", "")
                (cur if in_event else attrs)[key] = val
            elif tag == "event":
                in_event = False
                meta["events"] += 1
                if "concept:name" in cur and "time:timestamp" in cur:
                    events.append((cur["concept:name"], parse_ts(cur["time:timestamp"])))
                if meta["events"] % 200_000 == 0:
                    print(f"  ... {meta['events']:,} events", file=sys.stderr)
            elif tag == "trace":
                in_trace = False
                meta["cases"] += 1
                analyze_case(attrs, events, stats, meta)
                elem.clear()
                if root is not None:
                    root.clear()
    return stats, meta


def pct(a: int, b: int) -> str:
    return f"{a / b:.1%}" if b else "n/a"


def render(stats, meta) -> str:
    out = ["# BPI Challenge 2019: goods-receipt check", "",
           f"Cases: {meta['cases']:,}. Events: {meta['events']:,}. "
           "Classes for each Record Invoice Receipt: A = goods receipt before it, "
           "B = only a service entry sheet before it, C = neither.", ""]
    for dim, title in (("all", "All items"), ("Item Category", "By item category"),
                       ("Item Type", "By item type")):
        rows = sorted(((v, b) for (d, v), b in stats.items() if d == dim), key=lambda r: -r[1].c["cases"])
        out += [f"## {title}", "",
                "| Group | Cases | Invoice receipts | A: receipt before | B: service sheet only | C: neither "
                "| Cases cleared | Cleared with no receipt or service sheet |",
                "|---|---|---|---|---|---|---|---|"]
        for v, b in rows:
            c = b.c
            out.append(f"| {v} | {c['cases']:,} | {c['rir']:,} | {c['A']:,} ({pct(c['A'], c['rir'])}) "
                       f"| {c['B']:,} ({pct(c['B'], c['rir'])}) | {c['C']:,} ({pct(c['C'], c['rir'])}) "
                       f"| {c['cleared_cases']:,} | {c['cleared_without_receipt_cases']:,} "
                       f"({pct(c['cleared_without_receipt_cases'], c['cleared_cases'])}) |")
        out.append("")
        out += [f"What happened next to class C invoice receipts ({title.lower()})", "",
                "| Group | Class C | Goods receipt came later | Median days to that receipt "
                "| Cleared later | Payment block removed later |", "|---|---|---|---|---|---|"]
        for v, b in rows:
            c = b.c
            med = f"{statistics.median(b.gr_lags):.1f}" if b.gr_lags else "n/a"
            out.append(f"| {v} | {c['C']:,} | {pct(c['C_later_gr'], c['C'])} | {med} "
                       f"| {pct(c['C_later_clear'], c['C'])} | {pct(c['C_later_block_removed'], c['C'])} |")
        out.append("")

    out += ["## Timestamp check", "", "Events per year: " +
            ", ".join(f"{y}: {n:,}" for y, n in sorted(meta["years"].items())), ""]
    out.append(f"Cases where an event is dated earlier than the one before it: {meta['non_monotonic']:,}")
    if meta["early"]:
        out += ["", "First events dated before 2017 (case, activity, timestamp):", ""]
        out += [f"- {c} | {a} | {t}" for c, a, t in meta["early"]]
    out += ["", "## How to read this", "",
            "- In 3-way-match items, class C means the invoice arrived before the goods. The agent holds "
            "these. The 'goods receipt came later' columns show whether the real process also waited.",
            "- 'Cleared with no receipt or service sheet' is normal for 2-way match and consignment. "
            "In 3-way-match items it marks payments the agent's rule would have stopped. "
            "That is a signal to inspect, not proof of non-compliance.",
            "- Class B is where the agent has a gap: it does not treat a service entry sheet as a receipt.",
            "- The 2-way match row shows the invoices the agent would hold wrongly, since it has no "
            "2-way mode."]
    return "\n".join(out) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path", type=Path)
    ap.add_argument("--out", type=Path, help="write the Markdown report to this file (UTF-8)")
    args = ap.parse_args()
    if not args.path.exists():
        sys.exit(f"not found: {args.path}")
    stats, meta = collect(args.path)
    text = render(stats, meta)
    if args.out:
        args.out.write_text(text, encoding="utf-8")
        print(f"report written to {args.out}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
