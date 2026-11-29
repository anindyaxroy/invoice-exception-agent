#!/usr/bin/env python3
"""Profile a BPI Challenge style XES event log without loading it into memory.

Usage:  python profile_xes.py PATH_TO_LOG [--out profile.md] [--max-values 8]

Reads .xes, .xes.gz or a .zip containing one .xes file. Standard library only.
Prints a Markdown summary: size, activities, case-level and event-level attributes,
fields that look like quantity / price / amount, and the first trace as a sample.
"""

from __future__ import annotations

import argparse
import gzip
import io
import statistics
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

ATTR_TAGS = {"string", "int", "float", "date", "boolean", "id"}
HINTS = ("quant", "qty", "price", "amount", "value", "worth", "currency",
         "vendor", "supplier", "invoice", "receipt", "order", "net", "gross")
MAX_TRACKED = 60  # distinct values tracked per attribute before it counts as high-cardinality


def open_log(path: Path):
    if path.suffix == ".gz":
        return gzip.open(path, "rb")
    if path.suffix == ".zip":
        zf = zipfile.ZipFile(path)
        members = [n for n in zf.namelist() if n.lower().endswith(".xes")]
        if not members:
            sys.exit("no .xes file inside the zip")
        return io.BufferedReader(zf.open(members[0]))
    return open(path, "rb")


class AttrStats:
    def __init__(self) -> None:
        self.count = 0
        self.types: Counter[str] = Counter()
        self.values: Counter[str] = Counter()
        self.overflow = False

    def add(self, tag: str, value: str) -> None:
        self.count += 1
        self.types[tag] += 1
        if self.overflow:
            return
        self.values[value] += 1
        if len(self.values) > MAX_TRACKED:
            self.overflow = True
            self.values.clear()


def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def profile(path: Path):
    trace_attrs: dict[str, AttrStats] = defaultdict(AttrStats)
    event_attrs: dict[str, AttrStats] = defaultdict(AttrStats)
    activities: Counter[str] = Counter()
    lengths: list[int] = []
    sample: list[dict[str, str]] = []
    sample_trace_attrs: dict[str, str] = {}
    first_ts = last_ts = None
    n_traces = n_events = 0
    in_trace = in_event = False
    cur_len = 0
    cur_event: dict[str, str] = {}
    cur_trace_attrs: dict[str, str] = {}
    root = None

    with open_log(path) as fh:
        for ev, elem in ET.iterparse(fh, events=("start", "end")):
            tag = local(elem.tag)
            if ev == "start":
                if root is None:
                    root = elem
                if tag == "trace":
                    in_trace, cur_len, cur_trace_attrs = True, 0, {}
                elif tag == "event":
                    in_event, cur_event = True, {}
                continue
            if tag in ATTR_TAGS and in_trace:
                key, val = elem.get("key", ""), elem.get("value", "")
                if in_event:
                    event_attrs[key].add(tag, val)
                    cur_event[key] = val
                    if key == "concept:name":
                        activities[val] += 1
                    elif key == "time:timestamp":
                        first_ts = val if first_ts is None or val < first_ts else first_ts
                        last_ts = val if last_ts is None or val > last_ts else last_ts
                else:
                    trace_attrs[key].add(tag, val)
                    cur_trace_attrs[key] = val
            elif tag == "event":
                in_event = False
                n_events += 1
                cur_len += 1
                if n_traces == 0 and len(sample) < 12:
                    sample.append(cur_event)
                if n_events % 200_000 == 0:
                    print(f"  ... {n_events:,} events", file=sys.stderr)
            elif tag == "trace":
                in_trace = False
                n_traces += 1
                lengths.append(cur_len)
                if n_traces == 1:
                    sample_trace_attrs = cur_trace_attrs
                elem.clear()
                if root is not None:
                    root.clear()
    return {
        "traces": n_traces, "events": n_events, "lengths": lengths, "activities": activities,
        "trace_attrs": trace_attrs, "event_attrs": event_attrs, "first_ts": first_ts,
        "last_ts": last_ts, "sample": sample, "sample_trace_attrs": sample_trace_attrs,
    }


def fmt_attrs(title: str, attrs: dict[str, AttrStats], max_values: int) -> list[str]:
    out = [f"### {title}", "", "| Attribute | Type | Filled | Distinct values (top) |", "|---|---|---|---|"]
    for key, st in sorted(attrs.items()):
        types = "/".join(st.types)
        if st.overflow:
            vals = f"more than {MAX_TRACKED} distinct"
        else:
            top = ", ".join(f"{v} ({c:,})" for v, c in st.values.most_common(max_values))
            more = len(st.values) - max_values
            vals = top + (f", +{more} more" if more > 0 else "")
        out.append(f"| `{key}` | {types} | {st.count:,} | {vals} |")
    return out + [""]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path", type=Path)
    ap.add_argument("--max-values", type=int, default=8)
    ap.add_argument("--out", type=Path, help="write the Markdown profile to this file (UTF-8)")
    args = ap.parse_args()
    if not args.path.exists():
        sys.exit(f"not found: {args.path}")

    p = profile(args.path)
    ln = p["lengths"] or [0]
    out = [f"# XES profile: {args.path.name}", "",
           f"- traces (cases): {p['traces']:,}", f"- events: {p['events']:,}",
           f"- events per trace: min {min(ln)}, median {statistics.median(ln):g}, max {max(ln)}",
           f"- time range: {p['first_ts']} to {p['last_ts']}", ""]
    out += ["### Activities", "", "| Activity | Events |", "|---|---|"]
    out += [f"| {a} | {c:,} |" for a, c in p["activities"].most_common(60)] + [""]
    out += fmt_attrs("Case-level attributes", p["trace_attrs"], args.max_values)
    out += fmt_attrs("Event-level attributes", p["event_attrs"], args.max_values)

    names = set(p["trace_attrs"]) | set(p["event_attrs"])
    hits = sorted(n for n in names if any(h in n.lower() for h in HINTS))
    out += ["### Fields that may matter for invoice matching", "",
            ", ".join(f"`{h}`" for h in hits) if hits else "none found", ""]
    out += ["### First trace (sample)", "", f"case attributes: {p['sample_trace_attrs']}", ""]
    for e in p["sample"]:
        out.append(f"- {e}")
    text = "\n".join(out)
    if args.out:
        args.out.write_text(text + "\n", encoding="utf-8")
        print(f"profile written to {args.out}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())