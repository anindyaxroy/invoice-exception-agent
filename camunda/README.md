# Invoice exception handling on Camunda 8

A redesign of three-way-match exception handling, based on
the Python [invoice-exception-agent](../README.md) in this repository.

![Process](invoice-exception.png)

Status: a design prototype. The BPMN passes Camunda's lint rules for 8.10, and the DMN gives the same
decision as the Python `verify` step on 40,000 generated cases. It has not been run on a Camunda cluster,
and no job workers are included yet.

## Starting point
An invoice that fails the match goes to a queue, and a person decides to pay, park or bounce it.

In BPI Challenge 2019 (228,760 real invoice receipts), 16,916 of 209,128 receipts on
"invoice before goods receipt" items (8.1%) arrived before any goods receipt. In 97.8% of those a
receipt was recorded later, median 1.2 days. These holds mostly need waiting, not a person.
The log has no label for correct holds, so this shows how often the rule applies, not accuracy.

## Who handles each step
| Step | Handled by | Why |
|---|---|---|
| Fetch match facts | System | Verify must not depend on what the judge says |
| Judge and confidence | Rules today; an LLM can sit behind the same interface | Replaceable |
| Verify | DMN | Hard limits that can only make a decision stricter |
| Missing goods receipt | Process engine: message, with a 5-day timer | No human effort while waiting |
| Other exceptions | AI agent gathers evidence and drafts | Judgement over several sources |
| Release or return of a held invoice | AP clerk | The agent has no tool that pays or sends |

## Epics
| # | Increment | Acceptance criteria | Value measure |
|---|---|---|---|
| 1 | Straight-through match | Facts, judge and DMN run per invoice; every outcome has reason codes; re-matching an invoice does not flag it as its own duplicate | Share released with no touch |
| 2 | Wait for goods receipt | A receipt message for the PO restarts matching; after 5 days the case is escalated; receipts posted before the wait starts are not lost | Holds cleared with no touch; days to release |
| 3 | Clerk task | Form shows reasons and evidence; decision and comment are stored | Minutes per exception |
| 4 | AI investigation | Agent cites the records it used; cannot release, return or send; 10 model calls at most | Minutes per exception against epic 3; clerk override rate |

Baselines for the value measures come from the process owner before epic 1 goes live.

## Scenarios to test
1. Exact match: released.
2. Unknown order or duplicate number: returned.
3. No receipt, receipt arrives on day 2: released.
4. No receipt after 5 days: agent investigates, clerk decides.
5. Price 5% over the order: agent investigates, clerk decides.
6. Judge wrongly says release on 12,000 EUR: DMN holds it.

## To run it
Deploy the `.bpmn`, `.dmn` and `.form` to Camunda 8.10. Add a secret `ANTHROPIC_API_KEY` and check the
model name. Write workers for: `invoice-facts` (returns the DMN inputs plus `invoiceId`, `poId`),
`invoice-judge` (`proposedSeverity`, `reasons`, `confidence`), `payment-release`, `invoice-return`, and the four
`tool-*` jobs (each returns `toolCallResult`). Start with message `InvoiceReceived`.
Goods receipts publish `GoodsReceiptPosted` with correlation key `poId`, with a time-to-live so early ones are kept.
