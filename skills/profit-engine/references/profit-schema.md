# Profit input schema

One JSON object: `{"stores": [...]}`. Each store carries two periods —
`current` and `prior` — with the same eleven cost-bucket keys in each. A bucket
that wasn't supplied is `null`, not `0`.

```jsonc
{
  "stores": [
    {
      "name": "OZON-Store-A",
      "currency": "RUB",
      "current": {
        "revenue": 1180000,
        "cogs": 472000,
        "platform_commission": 177000,
        "advertising": 180600,
        "logistics": 94400,
        "warehousing": 30000,
        "returns": 15000,
        "refunds": 10000,
        "payment_fees": 5000,
        "penalties": 3000,
        "fx_impact": 0,
        "tax": 7000
      },
      "prior": {
        "revenue": 1000000,
        "cogs": 400000,
        "platform_commission": 150000,
        "advertising": 100000,
        "logistics": 80000,
        "warehousing": 30000,
        "returns": 15000,
        "refunds": 10000,
        "payment_fees": 5000,
        "penalties": 3000,
        "fx_impact": 0,
        "tax": 7000
      }
    }
  ]
}
```

## The eleven cost buckets

| Bucket | What it captures |
|---|---|
| `cogs` | Landed cost of the units actually sold this period |
| `platform_commission` | Marketplace's take-rate on the sale |
| `advertising` | Ad spend attributable to the store/period |
| `logistics` | Outbound freight/last-mile, this period's shipments |
| `warehousing` | Storage fees for the period, including long-term-storage surcharges |
| `returns` | Value of returned inventory (lost sale, not always lost margin — see note) |
| `refunds` | Cash refunded to customers, distinct from `returns` (a refund without a physical return is possible; a return with only partial refund is too) |
| `payment_fees` | Payment-processor/gateway fees |
| `penalties` | Marketplace penalties/fines (late shipment, listing violations, etc.) |
| `fx_impact` | Gain/loss from currency conversion, if revenue and costs are denominated differently — `0` is a real, valid value here, not a missing one |
| `tax` | VAT/sales tax borne by the seller (not tax collected on behalf of the platform and remitted, which nets out) |

## Why `null` and `0` are not interchangeable

The expense buckets are non-negative. `fx_impact` is signed: a positive
value is a loss/cost; a negative value is a gain. Consequently, a missing FX
value prevents even a profit upper bound. Missing revenue also prevents a bound
and marks the store incomplete. Numeric inputs must be finite numbers, not
booleans or strings. Missing costs remain `null`; an actual zero remains `0`.

## Currency and portfolio totals

Each store declares an uppercase three-letter `currency`. All its revenue and
cost fields must already be in that currency. `by_currency` always preserves
separate groups. Complete stores without currency are listed under
`stores_excluded_currency_missing`; no combined total is emitted when a complete
store's currency is unknown. Incomplete stores remain separately disclosed.

With multiple currencies and no FX inputs, `total_current_profit` and
`total_prior_profit` are null. A single-currency total carries its currency.
To request a converted grand total, supply this optional top-level object:

```json
{
  "fx": {
    "base_currency": "USD",
    "as_of": "2026-12-03",
    "source": "Named provider and snapshot/version",
    "rates": {"RUB": 0.01}
  }
}
```

A rate is **base-currency units per one source-currency unit**; the example is
illustrative, not a current market quote. Every included foreign currency needs
a positive finite rate. The base rate is 1. Source and ISO date/timestamp are
required. The output retains the rates and provenance.

The same snapshot converts both periods, producing a `constant_currency`
comparison. It is not historical FX attribution and does not replace the store's
own `fx_impact` cost/gain bucket. For actual period-specific translated P&L,
normalize and disclose each period's rate basis upstream.
