# Run report

Dataset: seed 42, 500 invoices. Policy: price tolerance 0.02, amount limit 10000.0, minimum confidence 0.6.

## Headline

| Method | Accuracy | Bad invoices released | Good invoices blocked |
|---|---|---|---|
| Agent (judge + evaluate + verify) | 100.0% | 0 / 195 (0.0%) | 0 / 305 (0.0%) |
| Baseline: strict exact match | 76.2% | 30 / 195 (15.4%) | 52 / 305 (17.1%) |
| Baseline: release everything | 61.0% | 195 / 195 (100.0%) | 0 / 305 (0.0%) |

## Confusion matrix (agent)

| expected \ actual | release | hold | return |
|---|---|---|---|
| release | 305 | 0 | 0 |
| hold | 0 | 150 | 0 |
| return | 0 | 0 | 45 |

## Accuracy by scenario (agent)

| Scenario | Invoices | Correct |
|---|---|---|
| borderline_price | 20 | 20 |
| clean | 218 | 218 |
| currency_mismatch | 10 | 10 |
| duplicate | 12 | 12 |
| duplicate_variant | 13 | 13 |
| high_value | 22 | 22 |
| no_receipt | 31 | 31 |
| partial_receipt | 35 | 35 |
| price_variance | 34 | 34 |
| qty_over_receipt | 33 | 33 |
| small_price_variance | 52 | 52 |
| unknown_po | 20 | 20 |

## Verify overrides

| Reason | Count |
|---|---|
| AMOUNT_OVER_LIMIT | 22 |
| LOW_CONFIDENCE | 20 |

## Limits

- The data is synthetic and the labels follow the same policy the agent enforces. These numbers check that the implementation behaves as specified. They do not estimate accuracy on real invoices.
- Each invoice has exactly one injected exception. Real invoices combine several.
- No real supplier master data, tax rules, or multi-line invoices are modelled.
