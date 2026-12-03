#!/usr/bin/env python3
"""
profit_waterfall.py — net profit per store, and a bucket-by-bucket bridge
explaining why it moved between two periods.

Converts "what's my profit" into either a real number or an honest upper
bound, and converts "why did it change" into a ranked list of cost-bucket
deltas instead of a single opaque total:

  completeness : any of the eleven cost buckets missing (null) for a period ->
                 the store's net profit for that period is not computed as a
                 number, it is reported as profit_incomplete with an upper
                 bound (revenue minus only the buckets that ARE known — an upper
                 bound exists only when revenue and signed FX impact are known)
  bridge       : for a store complete in both periods, profit_change is
                 decomposed into a revenue term and one term per cost
                 bucket, ranked by |contribution| so the largest driver of
                 the change is named explicitly, not buried in a total
  reconciliation: revenue_change - sum(cost_bucket_changes) must equal
                 profit_change for a complete store; a mismatch is flagged,
                 not hidden — it usually means an FX/currency inconsistency
  rollup       : portfolio totals are built only from stores complete in
                 both periods; incomplete stores are listed separately, never
                 blended into a total that would understate the real cost base

Exit 0 = report produced (even an incomplete one — that's an honest report).
Exit 1 = the input itself was invalid.

Input: a single JSON file (see references/profit-schema.md):
  stores[]: name, currency, current{revenue,...11 cost buckets...},
            prior{...same 11 buckets...}

Try it with no data:  python profit_waterfall.py --demo
The demo reproduces the exact scenario the skill exists for: GMV +18%,
profit -7%, with advertising spend named as the largest single driver of the
decline — plus a second store with a missing cost feed, reported as an
upper bound rather than a fabricated number.

Stdlib only — runs anywhere.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from datetime import datetime

COST_BUCKETS = [
    "cogs", "platform_commission", "advertising", "logistics", "warehousing",
    "returns", "refunds", "payment_fees", "penalties", "fx_impact", "tax",
]
RECONCILIATION_TOLERANCE = 0.01  # absolute currency-unit tolerance for float rounding


def _period_totals(period: dict) -> dict:
    """One period's known/missing cost buckets, and whatever can be computed from them."""
    if not isinstance(period, dict):
        raise ValueError("Each period must be an object")
    missing = [b for b in COST_BUCKETS if period.get(b) is None]
    known = {b: period[b] for b in COST_BUCKETS if period.get(b) is not None}
    revenue = period.get("revenue")
    for key, value in {**known, "revenue": revenue}.items():
        if value is None:
            continue
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f"{key} must be a finite number or null")
        if key != "fx_impact" and value < 0:
            raise ValueError(f"{key} must be non-negative; record FX gains as negative fx_impact")
    known_cost_total = sum(known.values())
    zero_buckets = [b for b, v in known.items() if v == 0]
    return {
        "revenue": revenue,
        "missing_buckets": missing,
        "known_cost_total": known_cost_total,
        "zero_buckets": zero_buckets,
        # Missing non-negative costs give an upper bound; unknown signed FX does not.
        "profit_upper_bound": (revenue - known_cost_total) if revenue is not None and "fx_impact" not in missing else None,
        "profit_complete": (revenue - known_cost_total) if isinstance(revenue, (int, float)) and not missing else None,
    }


def evaluate_store(store: dict) -> dict:
    if not isinstance(store, dict):
        raise ValueError("Each store must be an object")
    name = store.get("name", "unnamed")
    currency = store.get("currency")
    if currency is not None and (not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency)):
        raise ValueError(f"{name}: currency must be an uppercase three-letter code")
    current = store.get("current", {})
    prior = store.get("prior", {})

    cur = _period_totals(current)
    pri = _period_totals(prior)

    flags: list[dict] = []
    incomplete = bool(cur["missing_buckets"] or pri["missing_buckets"] or
                      cur["revenue"] is None or pri["revenue"] is None)
    if currency is None:
        flags.append({"severity": "warn", "code": "currency_missing",
                      "detail": "Store profit has no currency and is excluded from portfolio totals"})
    for label, period_result in (("current", cur), ("prior", pri)):
        if period_result["revenue"] is None:
            flags.append({"severity": "warn", "code": "revenue_missing", "detail": f"{label} revenue missing"})
    if cur["missing_buckets"]:
        flags.append({"severity": "warn", "code": "cost_bucket_missing",
                      "detail": f"current period missing: {cur['missing_buckets']}"})
    if pri["missing_buckets"]:
        flags.append({"severity": "warn", "code": "cost_bucket_missing",
                      "detail": f"prior period missing: {pri['missing_buckets']}"})
    for label, period_result in (("current", cur), ("prior", pri)):
        if period_result["zero_buckets"] and len(period_result["zero_buckets"]) >= 3:
            flags.append({"severity": "warn", "code": "suspiciously_clean",
                          "detail": f"{label} period has {len(period_result['zero_buckets'])} "
                                    f"zero-value cost buckets {period_result['zero_buckets']} — "
                                    "verify these are genuinely zero, not just unrecorded"})

    result = {
        "store": name,
        "currency": currency,
        "profit_incomplete": incomplete,
        "current": {"revenue": cur["revenue"], "profit_upper_bound": cur["profit_upper_bound"],
                    "net_profit": cur["profit_complete"]},
        "prior": {"revenue": pri["revenue"], "profit_upper_bound": pri["profit_upper_bound"],
                  "net_profit": pri["profit_complete"]},
        "flags": flags,
        "bridge": None,
    }

    if incomplete:
        return result

    # Full bridge only when both periods are complete.
    revenue_change = cur["revenue"] - pri["revenue"]
    bucket_changes = []
    for b in COST_BUCKETS:
        delta = current[b] - prior[b]
        if delta != 0:
            bucket_changes.append({"bucket": b, "prior": prior[b], "current": current[b], "change": delta})
    bucket_changes.sort(key=lambda r: abs(r["change"]), reverse=True)

    profit_change = cur["profit_complete"] - pri["profit_complete"]
    reconciled = revenue_change - sum(r["change"] for r in bucket_changes)
    mismatch = abs(reconciled - profit_change) > RECONCILIATION_TOLERANCE
    if mismatch:
        flags.append({"severity": "fail", "code": "bridge_mismatch",
                      "detail": f"revenue_change - cost_changes = {reconciled:.2f} but "
                                f"profit_change = {profit_change:.2f} — check for an FX/currency "
                                "inconsistency between periods"})

    result["bridge"] = {
        "revenue_change": revenue_change,
        "profit_change": profit_change,
        "cost_bucket_changes": bucket_changes,
        "largest_driver": bucket_changes[0] if bucket_changes else None,
        "reconciled": not mismatch,
    }
    return result


def evaluate(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise ValueError("Input must be an object")
    stores = payload.get("stores")
    if not isinstance(stores, list) or not stores:
        return {"stores": [], "portfolio": {"error": "no stores provided"}}

    rows = [evaluate_store(s) for s in stores]
    complete_rows = [r for r in rows if not r["profit_incomplete"]]
    incomplete_names = [r["store"] for r in rows if r["profit_incomplete"]]

    eligible = [r for r in complete_rows if r["currency"] is not None]
    unknown_currency = [r["store"] for r in complete_rows if r["currency"] is None]
    by_currency = {}
    for row in eligible:
        group = by_currency.setdefault(row["currency"], {
            "stores": [], "total_current_profit": 0, "total_prior_profit": 0,
        })
        group["stores"].append(row["store"])
        for period in ("current", "prior"):
            group[f"total_{period}_profit"] += row[period]["net_profit"]
    single_currency = next(iter(by_currency)) if len(by_currency) == 1 and not unknown_currency else None
    totals = by_currency.get(single_currency, {})
    portfolio = {
        "stores_included": [r["store"] for r in eligible],
        "stores_excluded_incomplete": incomplete_names,
        "stores_excluded_currency_missing": unknown_currency,
        "currency": single_currency,
        "by_currency": by_currency,
        "aggregation": "single_currency" if single_currency else "by_currency",
        "total_current_profit": totals.get("total_current_profit"),
        "total_prior_profit": totals.get("total_prior_profit"),
    }
    fx = payload.get("fx")
    if fx is not None:
        if not isinstance(fx, dict):
            raise ValueError("fx must be an object")
        base, as_of, source, rates = (fx.get(k) for k in ("base_currency", "as_of", "source", "rates"))
        if not isinstance(base, str) or not re.fullmatch(r"[A-Z]{3}", base):
            raise ValueError("fx.base_currency must be an uppercase three-letter code")
        if not isinstance(source, str) or not source.strip() or not isinstance(rates, dict):
            raise ValueError("fx requires a non-empty source and a rates object")
        try:
            datetime.fromisoformat(as_of[:-1] + "+00:00" if isinstance(as_of, str) and as_of.endswith("Z") else as_of)
        except (ValueError, TypeError):
            raise ValueError("fx.as_of must be an ISO date or timestamp") from None
        used_rates = {}
        for currency in by_currency:
            rate = rates.get(currency, 1 if currency == base else None)
            if (isinstance(rate, bool) or not isinstance(rate, (int, float)) or
                    not math.isfinite(rate) or rate <= 0 or (currency == base and rate != 1)):
                raise ValueError(f"Missing or invalid FX rate for {currency} (base units per source unit)")
            used_rates[currency] = rate
        portfolio.update(currency=base, aggregation="constant_currency", fx={
            "as_of": as_of, "source": source, "rates": used_rates,
            "basis": "Same declared snapshot applied to both periods; not historical FX attribution",
        })
        for period in ("current", "prior"):
            portfolio[f"total_{period}_profit"] = (
                sum(group[f"total_{period}_profit"] * used_rates[currency]
                    for currency, group in by_currency.items()) if eligible and not unknown_currency else None
            )
    return {"stores": rows, "portfolio": portfolio}


# ─────────────────────────── demo ───────────────────────────────────────────
def _period(revenue, cogs, commission, advertising, logistics, warehousing,
            returns=15000, refunds=10000, payment_fees=5000, penalties=3000, fx_impact=0, tax=7000):
    return {"revenue": revenue, "cogs": cogs, "platform_commission": commission,
            "advertising": advertising, "logistics": logistics, "warehousing": warehousing,
            "returns": returns, "refunds": refunds, "payment_fees": payment_fees,
            "penalties": penalties, "fx_impact": fx_impact, "tax": tax}


DEMO_INPUT = {
    "stores": [
        {
            "name": "OZON-Store-A",
            "currency": "RUB",
            # GMV +18%, but advertising nearly doubled — net profit falls 7%
            # even though every other cost scaled in line with revenue.
            "current": _period(1180000, 472000, 177000, 180600, 94400, 30000),
            "prior": _period(1000000, 400000, 150000, 100000, 80000, 30000),
        },
        {
            "name": "WB-Store-B",
            "currency": "RUB",
            # advertising feed for this store hasn't synced this period —
            # the gate refuses to guess it, reports an upper bound instead.
            "current": {**_period(430000, 190000, 60000, None, 35000, 12000),
                        "advertising": None},
            "prior": _period(410000, 180000, 58000, 42000, 33000, 12000),
        },
    ]
}


def demo() -> int:
    print("=" * 68)
    print("DEMO - profit-engine: GMV up, profit down, and one incomplete store")
    print("=" * 68)
    report = evaluate(DEMO_INPUT)
    for row in report["stores"]:
        print(f"\n> {row['store']}  incomplete={row['profit_incomplete']}")
        if row["profit_incomplete"]:
            print(f"  current profit_upper_bound: {row['current']['profit_upper_bound']}")
            print(f"  prior   profit_upper_bound: {row['prior']['profit_upper_bound']}")
        else:
            print(f"  current net_profit: {row['current']['net_profit']}")
            print(f"  prior   net_profit: {row['prior']['net_profit']}")
            b = row["bridge"]
            print(f"  revenue_change: {b['revenue_change']:+.0f}   profit_change: {b['profit_change']:+.0f}"
                  f"   reconciled={b['reconciled']}")
            print("  bridge (largest driver first):")
            for c in b["cost_bucket_changes"][:4]:
                print(f"    {c['bucket']:20s} {c['prior']:>10.0f} -> {c['current']:>10.0f}  ({c['change']:+.0f})")
        for f in row["flags"]:
            print(f"  [{f['severity'].upper():4}] {f['code']}: {f['detail']}")
    print(f"\nPortfolio: {report['portfolio']}")

    a_row = next(r for r in report["stores"] if r["store"] == "OZON-Store-A")
    b_row = next(r for r in report["stores"] if r["store"] == "WB-Store-B")
    ok = (
        not a_row["profit_incomplete"]
        and a_row["bridge"]["profit_change"] < 0
        and a_row["bridge"]["revenue_change"] > 0
        and a_row["bridge"]["largest_driver"]["bucket"] == "advertising"
        and a_row["bridge"]["reconciled"]
        and b_row["profit_incomplete"]
    )
    print("\n" + ("demo OK - revenue up, profit down, advertising named as the driver; "
                  "incomplete store bounded, not guessed" if ok else "demo UNEXPECTED - check implementation"))
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Profit waterfall and bridge")
    ap.add_argument("input", nargs="?", help="path to INPUT.json")
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args(argv)
    if args.demo:
        return demo()
    if not args.input:
        ap.error("provide INPUT.json (or use --demo)")
    try:
        with open(args.input) as f:
            report = evaluate(json.load(f))
    except (OSError, ValueError) as exc:
        print(f"Invalid input: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
