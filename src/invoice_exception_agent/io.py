"""CSV and JSON persistence for datasets and decisions."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from .models import Dataset, Decision, GoodsReceipt, Invoice, PurchaseOrder

_FILES = {
    "po": "purchase_orders.csv",
    "gr": "goods_receipts.csv",
    "inv": "invoices.csv",
    "labels": "labels.csv",
    "meta": "meta.json",
}


def _write_csv(path: Path, header: list[str], rows: list[list[object]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def write_dataset(dataset: Dataset, directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    _write_csv(
        directory / _FILES["po"],
        ["po_id", "supplier_id", "sku", "qty_ordered", "unit_price", "currency"],
        [
            [p.po_id, p.supplier_id, p.sku, p.qty_ordered, p.unit_price, p.currency]
            for p in dataset.purchase_orders
        ],
    )
    _write_csv(
        directory / _FILES["gr"],
        ["gr_id", "po_id", "qty_received"],
        [[g.gr_id, g.po_id, g.qty_received] for g in dataset.goods_receipts],
    )
    _write_csv(
        directory / _FILES["inv"],
        ["invoice_id", "supplier_id", "invoice_number", "po_id", "qty_billed", "unit_price", "currency"],
        [
            [i.invoice_id, i.supplier_id, i.invoice_number, i.po_id, i.qty_billed, i.unit_price, i.currency]
            for i in dataset.invoices
        ],
    )
    if dataset.labels:
        _write_csv(
            directory / _FILES["labels"],
            ["invoice_id", "scenario", "expected_decision"],
            [[k, s, d.value] for k, (s, d) in dataset.labels.items()],
        )
    if dataset.meta:
        (directory / _FILES["meta"]).write_text(
            json.dumps(dataset.meta, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )


def read_dataset(directory: Path) -> Dataset:
    for key in ("po", "gr", "inv"):
        if not (directory / _FILES[key]).exists():
            raise FileNotFoundError(f"missing {_FILES[key]} in {directory}")

    pos = [
        PurchaseOrder(r["po_id"], r["supplier_id"], r["sku"], int(r["qty_ordered"]),
                      float(r["unit_price"]), r["currency"])
        for r in _read_csv(directory / _FILES["po"])
    ]
    grs = [
        GoodsReceipt(r["gr_id"], r["po_id"], int(r["qty_received"]))
        for r in _read_csv(directory / _FILES["gr"])
    ]
    invoices = [
        Invoice(r["invoice_id"], r["supplier_id"], r["invoice_number"], r["po_id"],
                int(r["qty_billed"]), float(r["unit_price"]), r["currency"])
        for r in _read_csv(directory / _FILES["inv"])
    ]
    labels = {}
    labels_path = directory / _FILES["labels"]
    if labels_path.exists():
        labels = {
            r["invoice_id"]: (r["scenario"], Decision(r["expected_decision"]))
            for r in _read_csv(labels_path)
        }
    meta = {}
    meta_path = directory / _FILES["meta"]
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    return Dataset(pos, grs, invoices, labels, meta)
