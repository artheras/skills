---
name: profit-engine
description: >-
  Compute per-store operating profit and explain period changes using complete cost buckets, explicit currencies, and attributed FX inputs.
  Trigger for
  "这个月净利润",
  "为什么GMV涨了利润却跌了",
  "多店利润汇总",
  "利润是从哪掉的",
  "monthly net profit",
  "why did profit drop while revenue grew",
  "profit bridge",
  "which cost is eating my margin".
  Excludes an already-known single figure, tax filing, and statutory accounting. Missing costs or currency must remain visible.
---

# Profit Engine

`revenue - COGS` is not a profit number, it is a rumor. The real answer needs
platform commission, ad spend, logistics, warehousing, returns, refunds,
payment processing fees, penalties, FX movement, and tax all in the same
ledger — and the moat isn't the subtraction, it's refusing to subtract a cost
bucket nobody actually supplied. Reporting a clean profit number built by
treating a missing ad-spend feed as zero cost is not optimism, it is the
single most common way a seller's own dashboard lies to them: GMV up 18%,
"profit" up too, because the platform's rising ad bill just wasn't in the
number.

## Authority boundary (read first)

This skill produces a **profit report**, not an accounting filing and not a
tax position. It has no opinion on statutory treatment, depreciation
schedules, or filing deadlines — a missing or wrong number here costs a
seller a bad decision, not a compliance violation, and it should never be
handed to a tax authority as-is.

## Order-level settlement evidence

When the request includes order/refund/platform-ledger/payout exports, use
`finance.reconcile_orders` if that connected read-only tool is available. Read
[references/order-reconciliation.md](references/order-reconciliation.md) for its
minor-unit schema and exception rules. Refund records are expectations used to
match cash postings; do not deduct both a refund record and its ledger debit.
Physical returns need separate inventory/COGS treatment. If the connector is
absent, report settlement reconciliation as unavailable and keep the operating
profit view explicitly unreconciled. Never invent a finance tool result.

## Workflow — order matters

1. **Gather per-store, per-period cost buckets** — revenue and all eleven cost
   lines, for the current period and the comparison (prior) period. See
   `references/profit-schema.md`.
2. **Refuse to zero-fill a missing bucket.** A cost bucket that wasn't
   supplied is `null`, not `0` — filling it with zero always moves reported
   profit in the flattering direction (higher), which is exactly the error
   a seller least wants from this tool. A store with any missing bucket gets
   `profit_incomplete: true` and no net-profit number. An upper bound is
   available only when revenue and the signed FX bucket are known.
3. **Run `python scripts/profit_waterfall.py INPUT.json`** (or `--demo`) — it
   computes net profit per store, then a **bridge**: the profit change
   between periods decomposed into a revenue-change term and one term per
   cost bucket, ranked by how much of the change each one explains.
4. **Lead with the bridge, not the total.** "Net profit is ¥X" answers the
   wrong question when the real ask is "why did it move." The largest
   magnitude line in the bridge is the headline, e.g. "advertising spend
   explains 42% of this month's profit decline, more than the revenue gain
   offset."
5. **Reconcile.** `revenue_change - sum(cost_bucket_changes)` must equal
   `profit_change` when both periods are complete for a store — the script
   checks this and flags `bridge_mismatch` if it doesn't, which usually means
   an FX or currency-normalization inconsistency between periods rather than
   a real business change.
6. **Roll up across stores** only from stores with complete data in both
   periods and an explicit currency. Report `by_currency` groups; a mixed-
   currency grand total stays null unless a positive FX snapshot with base
   currency, `as_of`, source, and rates was supplied. The same snapshot is
   applied to both periods and labeled constant-currency, not historical FX
   attribution. List incomplete and currency-missing stores separately.

## Guardrails

- Missing cost bucket → `null` input, `profit_incomplete: true` output, net
  profit absent — never zero-filled. If FX is missing, an upper bound is also
  unavailable because an unknown FX gain could increase profit.
- All-zero cost buckets for a store are flagged `suspiciously_clean` (WARN) —
  more often an unrecorded feed than a genuinely cost-free store.
- Portfolio-level totals require complete data and known currencies. Preserve
  currency units; never add USD and RUB directly. Read the input schema for
  the exact FX conversion contract.
- The bridge decomposition must reconcile to the reported profit change for
  any store with complete data in both periods, or it is flagged, not hidden.
- This is an operating-profit view, not a tax or statutory filing — never
  represented as one.
