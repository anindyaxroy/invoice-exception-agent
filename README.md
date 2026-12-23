# invoice-exception-agent

[![CI](https://github.com/anindyaxroy/invoice-exception-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/anindyaxroy/invoice-exception-agent/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Invoices that fail three-way match pile up in an exception queue, and someone has to decide whether to pay, park or bounce each one. This agent makes that call, gives a reason code for every decision, and puts a verification layer in front of the payment so a faulty judge cannot release an invoice that breaks a hard rule.
On 500 seeded synthetic invoices it released 0 of 195 bad ones and blocked 0 of 305 good ones, against 30 and 52 for a strict exact-match rule. The data is synthetic, so this shows the code behaves as specified, not how it would do on real invoices.

## Quickstart

Python 3.10 or newer. No dependencies and no API key.

```bash
git clone https://github.com/anindyaxroy/invoice-exception-agent
cd invoice-exception-agent
pip install -e .
invoice-agent demo
```

That generates a dataset (seed 42), runs the agent, and writes `demo/decisions.jsonl`, `demo/metrics.json` and `demo/report.md`. A copy of the report is in [docs/sample-report.md](docs/sample-report.md).

## How it works

```mermaid
flowchart LR
    A[Invoice, purchase order, goods receipts] --> J[Judge: proposes release, hold or return]
    J --> E[Evaluate: confidence from reference data]
    E --> V[Verify: hard invariants, can only tighten]
    V --> D[Decision, reason codes, audit log]
```

- **Judge** runs the three-way match and proposes a decision. It is a protocol, so a different implementation (for example an LLM-backed one) can replace the rule-based one.
- **Evaluate** scores confidence from the distance to the nearest decision boundary. It reads the reference data, not the evidence the judge attached, so a judge cannot raise its own score.
- **Verify** re-derives the facts it needs and can only make a decision stricter (release, then hold, then return). It never upgrades one. A judge that approves everything still cannot get a bad invoice released; `tests/test_pipeline.py` checks this.

`hold` means a human reviews it. `return` means the invoice goes back to the supplier.

### Decision policy

| Condition | Decision |
|---|---|
| Purchase order does not exist | return |
| Same supplier and invoice number already seen (ignoring case, spaces and punctuation) | return |
| Invoice currency differs from the purchase order | hold |
| No goods receipt for the order | hold |
| Billed quantity exceeds received quantity | hold |
| Unit price deviates from the order by more than 2% | hold |
| Amount above 10,000 | hold, needs human approval |
| Price within 2% but close to the edge (confidence below 0.6) | hold |
| Everything else | release |

The thresholds are flags: `--price-tolerance`, `--amount-limit`, `--min-confidence`.

## Results

Seed 42, 500 invoices, default policy. Regenerate with `invoice-agent demo`.

| Method | Accuracy | Bad invoices released | Good invoices blocked |
|---|---|---|---|
| Agent (judge, evaluate, verify) | 100.0% | 0 / 195 | 0 / 305 |
| Baseline: strict exact match | 76.2% | 30 / 195 (15.4%) | 52 / 305 (17.1%) |
| Baseline: release everything | 61.0% | 195 / 195 | 0 / 305 |

"Bad" means the invoice should not be paid as is. Verify changed 42 of the judge's proposals: 22 over the amount limit and 20 too close to the tolerance edge. The strict baseline fails because it has no amount limit, compares invoice numbers as raw strings (so re-formatted duplicates get through), and treats every mismatch the same.

### Limits

- The generator injects one exception per invoice and labels it using the same policy the agent enforces. 100% is therefore the expected outcome and only shows that the implementation matches the specification.
- Real invoices combine several problems, have multiple lines, tax, rounding and messy master data. None of that is modelled.
- There is one seed in the headline. The tests run others, but this is not a variance study.

## Real-data check: BPI Challenge 2019

The agent cannot run end to end on [BPI Challenge 2019](https://doi.org/10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1) (van Dongen, 4TU.ResearchData), a real purchase-to-pay event log, because the log has no invoice quantity or unit price. What it can test is one rule: no goods receipt, no release. `benchmarks/bpic2019_receipt_check.py` asks, for every invoice receipt, whether a goods receipt was already recorded in the same purchase-order item. Full output: [docs/bpic2019-receipt-check.md](docs/bpic2019-receipt-check.md). The log itself is not in this repository.

228,760 invoice receipts across 251,734 purchase-order items:

| Finding | Number |
|---|---|
| Invoice receipts on 3-way-match "invoice before GR" items that arrived before any goods receipt (the agent would hold these) | 16,916 of 209,128 (8.1%) |
| Of those, goods receipt recorded later | 97.8%, median 1.2 days later |
| Of those, payment block removed later | 96.0% |
| Cleared 3-way-match items with no goods receipt recorded at clearing time (the rule would have stopped these) | 735 of 183,374 (0.4%) |
| Invoice receipts on 2-way-match items, where no goods receipt is expected (the agent has no 2-way mode and would hold all of them wrongly) | 695 of 228,760 (0.3%) |

What this means for the design: a hold is usually temporary. In the real process the goods arrive within days and the invoice is released, so held invoices need to be re-evaluated when a receipt is recorded. The agent currently makes one pass.

Limits:

- The log has no label saying which invoices should have been held. These numbers show how often the rule applies and what the process did next. They are not an accuracy measure.
- The 735 payments are candidates to inspect, not proven violations. A receipt may have been recorded another way or cancelled.
- "Cleared later" means a clearing event followed the invoice receipt in the same item, not necessarily that this invoice was the one cleared.
- 318 of 1,595,923 events (0.02%) are dated before 2018, the earliest in 1948. Events inside every item are in chronological order, so the check is not affected.
- Service entry sheets were also checked. No invoice receipt relied on one in place of a goods receipt in this log.

## Your own data

`invoice-agent run --data <dir> --out <dir>` reads three CSV files from `<dir>`. If a `labels.csv` is present it also scores the run.

| File | Columns |
|---|---|
| `purchase_orders.csv` | `po_id, supplier_id, sku, qty_ordered, unit_price, currency` |
| `goods_receipts.csv` | `gr_id, po_id, qty_received` |
| `invoices.csv` | `invoice_id, supplier_id, invoice_number, po_id, qty_billed, unit_price, currency` |
| `labels.csv` (optional) | `invoice_id, scenario, expected_decision` |

Invoices are processed in file order, and the first occurrence of an invoice number is the original.

## Roadmap

- [ ] Re-evaluate held invoices when a goods receipt is recorded (see the BPI Challenge 2019 check)
- [ ] Two-way match mode for items that need no goods receipt
- [ ] Checks for changed vendor bank details, invoice dates before the order date, and invoice vendor differing from the order's vendor
- [ ] Multi-line invoices and several invoices per purchase order
- [ ] Tax, rounding and unit-of-measure handling
- [ ] LLM-backed judge behind the `Judge` protocol, with Verify unchanged
- [ ] Export decisions as an event log for process mining
- [ ] BPMN / Camunda integration: emit decisions as process events
- [ ] Evaluate on a public purchase-to-pay event log such as BPI Challenge 2019

## Development

```bash
pip install -e ".[dev]"
ruff check .
pytest
```

## License

MIT. See [LICENSE](LICENSE).

## Camunda 8 version

The same exception process as a BPMN model with a DMN verify step: [camunda/](camunda/README.md). Design prototype, not yet run on a cluster.
