"""The BPIC 2019 receipt check, tested on a tiny hand-built log with known answers."""

import gzip
import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent / "benchmarks" / "bpic2019_receipt_check.py"

BEFORE, AFTER = "3-way match, invoice before GR", "3-way match, invoice after GR"
TWO_WAY, CONSIGN = "2-way match", "Consignment"
CREATE, RIR, RGR = "Create Purchase Order Item", "Record Invoice Receipt", "Record Goods Receipt"
CGR, SES = "Cancel Goods Receipt", "Record Service Entry Sheet"
CLR, RPB = "Clear Invoice", "Remove Payment Block"


def _case(cid, category, item_type, events):
    parts = [
        f'<trace><string key="concept:name" value="{cid}"/>'
        f'<string key="Item Category" value="{category}"/><string key="Item Type" value="{item_type}"/>'
    ]
    for activity, ts in events:
        parts.append(
            f'<event><string key="concept:name" value="{activity}"/>'
            f'<date key="time:timestamp" value="{ts}"/></event>'
        )
    parts.append("</trace>")
    return "".join(parts)


def _ts(day, hour=10):
    return f"2018-01-{day:02d}T{hour:02d}:00:00.000Z"


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    cases = [
        # invoice first, goods three days later, block removed, cleared
        _case("c1", BEFORE, "Standard", [(CREATE, _ts(1)), (RIR, "2018-02-01T10:00:00.000Z"),
              (RGR, "2018-02-04T10:00:00.000Z"), (RPB, "2018-02-04T11:00:00.000Z"),
              (CLR, "2018-02-14T10:00:00.000Z")]),
        _case("c2", AFTER, "Standard", [(CREATE, _ts(1)), (RGR, _ts(5)), (RIR, _ts(7)), (CLR, _ts(20))]),
        _case("c3", TWO_WAY, "Limit", [(CREATE, _ts(1)), (RIR, _ts(7)), (CLR, _ts(20))]),
        _case("c4", BEFORE, "Service", [(CREATE, _ts(1)), (SES, _ts(3)), (RIR, _ts(7)), (CLR, _ts(20))]),
        # invoice cleared although no goods receipt was ever recorded
        _case("c5", BEFORE, "Standard", [(CREATE, _ts(1)), (RIR, _ts(7)), (CLR, _ts(20))]),
        _case("c6", CONSIGN, "Consignment", [(CREATE, _ts(1)), (RGR, _ts(5))]),
        # a cancelled goods receipt no longer counts
        _case("c7", AFTER, "Standard", [(CREATE, _ts(1)), (RGR, _ts(5)), (CGR, _ts(6)), (RIR, _ts(7))]),
        _case("c8", AFTER, "Standard", [(CREATE, "1948-01-26T22:59:00.000Z")]),
        _case("c9", CONSIGN, "Consignment", [(CREATE, _ts(5)), (RGR, _ts(4))]),  # out of order
    ]
    xml = '<?xml version="1.0"?><log xmlns="http://www.xes-standard.org/">' + "".join(cases) + "</log>"
    path = tmp_path_factory.mktemp("xes") / "bpic_like.xes.gz"
    with gzip.open(path, "wt") as fh:
        fh.write(xml)

    spec = importlib.util.spec_from_file_location("receipt_check", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    stats, meta = module.collect(path)
    return module, stats, meta


def test_invoice_before_goods_receipt_category(result):
    _, stats, _ = result
    b = stats[("Item Category", BEFORE)]
    assert (b.c["cases"], b.c["rir"]) == (3, 3)
    assert (b.c["A"], b.c["B"], b.c["C"]) == (0, 1, 2)
    assert b.c["C_later_gr"] == 1 and b.gr_lags == [3.0]
    assert b.c["C_later_clear"] == 2 and b.c["C_later_block_removed"] == 1
    assert (b.c["cleared_cases"], b.c["cleared_without_receipt_cases"]) == (3, 1)


def test_cancelled_receipt_does_not_count(result):
    _, stats, _ = result
    a = stats[("Item Category", AFTER)]
    assert (a.c["cases"], a.c["cases_with_rir"]) == (3, 2)
    assert (a.c["A"], a.c["C"]) == (1, 1)
    assert a.c["cleared_without_receipt_cases"] == 0


def test_two_way_match_is_all_class_c_and_cleared_without_receipt(result):
    _, stats, _ = result
    w = stats[("Item Category", TWO_WAY)]
    assert (w.c["C"], w.c["cleared_without_receipt_cases"]) == (1, 1)


def test_totals_and_item_types(result):
    _, stats, _ = result
    total = stats[("all", "ALL")]
    assert (total.c["cases"], total.c["rir"]) == (9, 6)
    assert (total.c["A"], total.c["B"], total.c["C"]) == (1, 1, 4)
    assert stats[("Item Type", "Service")].c["B"] == 1
    assert stats[("Item Category", CONSIGN)].c["rir"] == 0


def test_timestamp_checks(result):
    module, stats, meta = result
    assert meta["years"][1948] == 1
    assert meta["non_monotonic"] == 1
    assert meta["early"][0][0] == "c8"
    text = module.render(stats, meta)
    assert "## Timestamp check" in text and "1948: 1" in text
