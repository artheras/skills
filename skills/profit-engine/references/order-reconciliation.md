# Order-level receivable and payout reconciliation

Use the connected read-only `finance.reconcile_orders(payload)` tool when actual
order, refund, platform-ledger and settlement exports are supplied. No network,
credentials, live payments, or bid/order mutations are involved. If the tool is
not installed, say this reconciliation is unavailable; do not invent its result.

Amounts are integers in each currency's minor units, not floats or formatted
money strings. A reconciliation covers exactly one `merchant_id`. Records that
explicitly name another merchant are rejected. Currency is required on every
monetary record; different currencies are never silently converted or combined.

```json
{
  "merchant_id": "seller-1",
  "orders": [
    {"order_id": "o1", "currency": "USD", "gross_minor": 10000,
     "discount_minor": 0, "expected_fee_minor": 500}
  ],
  "refunds": [
    {"refund_id": "r1", "order_id": "o1", "currency": "USD", "amount_minor": 2000}
  ],
  "ledger": [
    {"event_id": "e1", "order_id": "o1", "kind": "sale", "currency": "USD",
     "amount_minor": 10000, "settlement_id": "s1"},
    {"event_id": "e2", "order_id": "o1", "kind": "refund", "currency": "USD",
     "amount_minor": 2000, "refund_id": "r1", "settlement_id": "s1"},
    {"event_id": "e3", "order_id": "o1", "kind": "fee", "currency": "USD",
     "amount_minor": 500, "settlement_id": "s1"}
  ],
  "returns": [{"return_id": "physical-1", "order_id": "o1"}],
  "settlements": [{"settlement_id": "s1", "currency": "USD", "paid_minor": 7500}]
}
```

`gross_minor - discount_minor` is the expected sale posting. `expected_fee_minor`
is independent fee evidence; missing fees are unverified, never assumed zero.
Optional signed `expected_adjustment_minor` defaults to zero. Ledger sale, fee,
and refund amounts are positive magnitudes; adjustment amounts are signed.
Settlement `paid_minor` may be signed for net debit statements.

The example's net receivable is 7500. The refund export is an expectation matched
to its ledger debit, not another 2000 deduction. Physical returns are recorded
but have no direct cash effect in this calculation; inventory and COGS treatment
are separate. Multiple partial postings of one refund may reconcile if their
sum matches that refund's expected amount.

Stable IDs deduplicate byte-equivalent parsed records. Conflicting records with
the same ID fail input validation. Distinct duplicated cash events cannot be
ignored merely because their amounts match: the resulting posting or payout
discrepancy remains an exception. Orders, refunds, and settlements need stable
source IDs; never invent IDs that hide duplicated statement imports.

Output includes order posting totals, expected refunds, net receivables,
settlement differences, duplicate counts, and structured exceptions. Missing
references, unallocated postings, currency differences, unverified fees, and
unmatched payouts prevent `reconciled`. Invalid input returns `invalid_input`.

This is an exported-ledger control, not net profit, accrual accounting, tax,
FX valuation, or confirmation of a bank transfer's finality. Statement-level
fees without order allocation must be mapped transparently upstream; unmatched
entries remain exceptions. Before feeding any figures into the operating-profit
view, establish the source's gross/net revenue and cost treatment to avoid
counting an already-netted refund or fee twice.
