# BPI Challenge 2019: goods-receipt check, full output

Log: van Dongen, B.F. (2019). *BPI Challenge 2019*. 4TU.ResearchData. https://doi.org/10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1 (not included in this repository).

Produced with `python benchmarks/bpic2019_receipt_check.py BPI_Challenge_2019.xes --out receipt_check.md` on 2026-11-29. Below is the script's output with its headings moved down one level. The README summarises it.

## BPI Challenge 2019: goods-receipt check

Cases: 251,734. Events: 1,595,923. Classes for each Record Invoice Receipt: A = goods receipt before it, B = only a service entry sheet before it, C = neither.

### All items

| Group | Cases | Invoice receipts | A: receipt before | B: service sheet only | C: neither | Cases cleared | Cleared with no receipt or service sheet |
|---|---|---|---|---|---|---|---|
| ALL | 251,734 | 228,760 | 211,149 (92.3%) | 0 (0.0%) | 17,611 (7.7%) | 183,677 | 1,038 (0.6%) |

What happened next to class C invoice receipts (all items)

| Group | Class C | Goods receipt came later | Median days to that receipt | Cleared later | Payment block removed later |
|---|---|---|---|---|---|
| ALL | 17,611 | 93.9% | 1.2 | 89.5% | 92.2% |

### By item category

| Group | Cases | Invoice receipts | A: receipt before | B: service sheet only | C: neither | Cases cleared | Cleared with no receipt or service sheet |
|---|---|---|---|---|---|---|---|
| 3-way match, invoice before GR | 221,010 | 209,128 | 192,212 (91.9%) | 0 (0.0%) | 16,916 (8.1%) | 173,698 | 734 (0.4%) |
| 3-way match, invoice after GR | 15,182 | 18,937 | 18,937 (100.0%) | 0 (0.0%) | 0 (0.0%) | 9,676 | 1 (0.0%) |
| Consignment | 14,498 | 0 | 0 (n/a) | 0 (n/a) | 0 (n/a) | 0 | 0 (n/a) |
| 2-way match | 1,044 | 695 | 0 (0.0%) | 0 (0.0%) | 695 (100.0%) | 303 | 303 (100.0%) |

What happened next to class C invoice receipts (by item category)

| Group | Class C | Goods receipt came later | Median days to that receipt | Cleared later | Payment block removed later |
|---|---|---|---|---|---|
| 3-way match, invoice before GR | 16,916 | 97.8% | 1.2 | 91.3% | 96.0% |
| 3-way match, invoice after GR | 0 | n/a | n/a | n/a | n/a |
| Consignment | 0 | n/a | n/a | n/a | n/a |
| 2-way match | 695 | 0.0% | n/a | 44.2% | 0.1% |

### By item type

| Group | Cases | Invoice receipts | A: receipt before | B: service sheet only | C: neither | Cases cleared | Cleared with no receipt or service sheet |
|---|---|---|---|---|---|---|---|
| Standard | 220,186 | 209,758 | 193,837 (92.4%) | 0 (0.0%) | 15,921 (7.6%) | 174,568 | 726 (0.4%) |
| Consignment | 14,498 | 0 | 0 (n/a) | 0 (n/a) | 0 (n/a) | 0 | 0 (n/a) |
| Service | 5,838 | 9,967 | 9,967 (100.0%) | 0 (0.0%) | 0 (0.0%) | 2,596 | 0 (0.0%) |
| Third-party | 5,490 | 5,528 | 4,673 (84.5%) | 0 (0.0%) | 855 (15.5%) | 4,520 | 6 (0.1%) |
| Subcontracting | 4,678 | 2,812 | 2,672 (95.0%) | 0 (0.0%) | 140 (5.0%) | 1,690 | 3 (0.2%) |
| Limit | 1,044 | 695 | 0 (0.0%) | 0 (0.0%) | 695 (100.0%) | 303 | 303 (100.0%) |

What happened next to class C invoice receipts (by item type)

| Group | Class C | Goods receipt came later | Median days to that receipt | Cleared later | Payment block removed later |
|---|---|---|---|---|---|
| Standard | 15,921 | 97.6% | 1.2 | 91.0% | 95.8% |
| Consignment | 0 | n/a | n/a | n/a | n/a |
| Service | 0 | n/a | n/a | n/a | n/a |
| Third-party | 855 | 100.0% | 1.8 | 95.9% | 98.2% |
| Subcontracting | 140 | 97.9% | 4.7 | 97.9% | 99.3% |
| Limit | 695 | 0.0% | n/a | 44.2% | 0.1% |

### Timestamp check

Events per year: 1948: 10, 1993: 9, 2001: 22, 2008: 45, 2015: 3, 2016: 6, 2017: 223, 2018: 1,550,468, 2019: 45,135, 2020: 2

Cases where an event is dated earlier than the one before it: 0

First events dated before 2017 (case, activity, timestamp):

- 2000000097_00001 | Vendor creates debit memo | 2001-02-23T22:59:00+00:00
- 2000000109_00001 | Vendor creates invoice | 2016-05-02T21:59:00+00:00
- 4507000647_00010 | Vendor creates debit memo | 2001-01-23T22:59:00+00:00
- 4507003966_00010 | Vendor creates invoice | 2015-11-30T22:59:00+00:00
- 4507003966_00010 | Vendor creates invoice | 2015-12-31T22:59:00+00:00

### How to read this

- In 3-way-match items, class C means the invoice arrived before the goods. The agent holds these. The 'goods receipt came later' columns show whether the real process also waited.
- 'Cleared with no receipt or service sheet' is normal for 2-way match and consignment. In 3-way-match items it marks payments the agent's rule would have stopped. That is a signal to inspect, not proof of non-compliance.
- Class B is where the agent has a gap: it does not treat a service entry sheet as a receipt.
- The 2-way match row shows the invoices the agent would hold wrongly, since it has no 2-way mode.
