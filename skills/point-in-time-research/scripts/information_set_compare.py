#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "numpy",
#   "pandas",
# ]
# ///
"""
information_set_compare.py — the A–D point-in-time information-set comparison.

Materializes four versions of the SAME factor panel that differ ONLY in the
data-time / data-version definition, holding factor formulas, universe, portfolio
rule and costs fixed. The contrast quantifies how much measured "alpha" is a
look-ahead/version artefact rather than genuine predictability.

  A  Extreme naive : activate at fiscal period_end ; LATEST (possibly revised) value
  B  Date corrected: activate at filing_date       ; LATEST value
  C  Acceptance aligned: full timestamp in strict mode, date otherwise; ORIGINAL value
  D  Execution aligned : next listed session after local disclosure date; ORIGINAL value

  A–B = activation-date error · B–C = version contamination · C–D = execution

Inputs (CSV):
  --facts   one row per FILED version (revisions => multiple rows per period):
              symbol, concept, period_end, period_start, filing_date, value
            concept ∈ {REVENUE, NET_INCOME, OPERATING_CASH_FLOW, TOTAL_ASSETS, SHARES}
            dates ISO (YYYY-MM-DD). period_start blank for instantaneous concepts.
            accepted_at: timezone-aware ISO timestamp, required with --strict.
  --prices  wide monthly adjusted close: first column `date`, one column per symbol.
  --sessions exchange CSV: session,market_open,market_close; required with --strict.
             Open/close timestamps include timezone offsets; provenance via --calendar-source.

Try it with no data:  python information_set_compare.py --demo

Depends only on pandas + numpy. The statistics (Newey–West alpha t, stationary
block bootstrap, Benjamini–Hochberg) are implemented inline — no statsmodels.
"""
from __future__ import annotations

import argparse
import math
import sys
from collections import defaultdict, namedtuple
from datetime import timedelta

import numpy as np
import pandas as pd

REVENUE, NET_INCOME, CFO = "REVENUE", "NET_INCOME", "OPERATING_CASH_FLOW"
TOTAL_ASSETS, SHARES = "TOTAL_ASSETS", "SHARES"
FACTORS = ["earnings_change", "revenue_growth", "profitability", "accruals", "value_composite"]
VARIANTS = ["A", "B", "C", "D"]
QV = namedtuple("QV", "event_time value period_start", defaults=[None])


# ───────────────────────── versions: original vs latest ─────────────────────────
def session_schedule(sessions, timezone="America/New_York"):
    """Validate an exchange-supplied open/close schedule; never infer holidays."""
    if sessions is None:
        return None
    required = {"session", "market_open", "market_close"}
    if not required <= set(sessions.columns) or sessions.empty:
        raise ValueError("sessions requires non-empty session, market_open, market_close columns")
    rows = []
    for row in sessions.to_dict("records"):
        day = pd.Timestamp(row["session"]).date()
        opened, closed = pd.Timestamp(row["market_open"]), pd.Timestamp(row["market_close"])
        if pd.isna(opened) or pd.isna(closed) or opened.tzinfo is None or closed.tzinfo is None:
            raise ValueError("Session open/close must include explicit timezones")
        opened, closed = opened.tz_convert("UTC"), closed.tz_convert("UTC")
        if opened >= closed or opened.tz_convert(timezone).date() != day:
            raise ValueError("Session labels must match the local open date, with open before close")
        rows.append((day, opened, closed))
    rows.sort()
    if len({day for day, _, _ in rows}) != len(rows):
        raise ValueError("Duplicate exchange sessions")
    if any(left[2] >= right[1] for left, right in zip(rows, rows[1:])):
        raise ValueError("Exchange sessions overlap")
    return rows


def build_versions(facts: pd.DataFrame, sessions=None, *, strict=False, timezone="America/New_York"):
    """-> {symbol: {concept: {ptype: [ver,...]}}}; ver has period_end/start/filing/tradable/original/latest."""
    out = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    schedule = session_schedule(sessions, timezone)
    if strict and schedule is None:
        raise ValueError("Strict PIT requires an exchange session schedule")
    facts = facts.dropna(subset=["symbol", "concept", "period_end", "filing_date", "value"]).copy()
    public_times = []
    for row in facts.to_dict("records"):
        accepted = row.get("accepted_at")
        if accepted is None or pd.isna(accepted) or str(accepted).strip() == "":
            if strict:
                raise ValueError("Strict PIT requires timezone-aware accepted_at for every fact")
            public = pd.Timestamp(row["filing_date"]).tz_localize(timezone)
        else:
            public = pd.Timestamp(accepted)
            if pd.isna(public) or public.tzinfo is None:
                raise ValueError("accepted_at must include an explicit timezone")
        public_times.append(public.tz_convert("UTC"))
    facts["_public_time"] = public_times
    # A quarter and its fiscal year may have the same end date and concept.
    # Only facts with the same start AND end are alternate filed versions.
    facts["_period_end"] = facts["period_end"].map(lambda value: pd.Timestamp(value).date())
    if "period_start" in facts:
        facts["_period_start"] = facts["period_start"].map(
            lambda value: None if pd.isna(value) or not str(value).strip() else pd.Timestamp(value).date()
        )
    else:
        facts["_period_start"] = None
    keys = ["symbol", "concept", "_period_end", "_period_start"]
    for (sym, concept, pend_d, pstart), g in facts.groupby(keys, sort=False, dropna=False):
        g = g.sort_values("_public_time", kind="stable")
        pstart = None if pd.isna(pstart) else pstart
        public = g["_public_time"].iloc[0]
        filing = public.tz_convert(timezone).date()
        if schedule is not None:
            if filing < schedule[0][0]:
                raise ValueError(f"Session schedule does not cover filing date {filing}")
            next_session = next((r for r in schedule if r[0] > filing), None)
            if next_session is None:
                raise ValueError(f"Session schedule has no session after filing date {filing}")
            tradable, tradable_time, _ = next_session
        else:
            # Weekends roll to Monday once, not Tuesday; holidays remain unknown.
            offset = 1 if filing.weekday() < 5 else 0
            tradable = np.busday_offset(np.datetime64(filing, "D"), offset, roll="forward").astype("datetime64[D]").astype(object)
            tradable_time = pd.Timestamp(tradable).tz_localize(timezone).tz_convert("UTC")
        ptype = _period_type(pstart, pend_d)
        out[sym][concept][ptype].append(dict(
            period_end=pend_d, period_start=pstart, filing=filing, tradable=tradable,
            public_time=public, tradable_time=tradable_time,
            original=float(g["value"].iloc[0]), latest=float(g["value"].iloc[-1])))
    return out


def _period_type(start, end):
    if start is None:
        return "instant"
    d = (end - start).days
    if 80 <= d <= 100:
        return "quarter"
    if 350 <= d <= 380:
        return "annual"
    if 100 < d < 350:
        return "ytd"
    return "other"


def _activation(variant, ver):
    return {"A": ver["period_end"], "B": ver["filing"], "C": ver["filing"], "D": ver["tradable"]}[variant]


def _value(variant, ver):
    return ver["original"] if variant in ("C", "D") else ver["latest"]


def _available(variant, ver, asof):
    if isinstance(asof, pd.Timestamp) and asof.tzinfo is not None:
        if variant in ("C", "D"):
            activation = ver["public_time"] if variant == "C" else ver["tradable_time"]
            return activation <= asof
        asof = asof.date()
    return _activation(variant, ver) <= asof


# ───────────────────────── quarterly reconstruction ─────────────────────────
def reconstruct_quarterly(annual, ytd, quarter):
    """Subtract only adjacent cumulative prefixes sharing a fiscal-year start."""
    explicit = defaultdict(set)
    prefixes = defaultdict(dict)
    derived = defaultdict(set)
    for row in quarter:
        if row.value is not None:
            explicit[row.event_time].add(row)
            # A discrete quarter is a candidate 3-month prefix only under its
            # own start date; a Q2 starting in April cannot seed a FY in January.
            if row.period_start is not None:
                prefixes[row.period_start][row.event_time] = row
    for row in [*ytd, *annual]:
        if row.value is not None and row.period_start is not None:
            prefixes[row.period_start][row.event_time] = row
    for rows in prefixes.values():
        ordered = sorted(rows.values(), key=lambda row: row.event_time)
        for prior, current in zip(ordered, ordered[1:]):
            if 80 <= (current.event_time - prior.event_time).days <= 105:
                start = prior.event_time + timedelta(days=1)
                derived[current.event_time].add(QV(current.event_time, current.value - prior.value, start))

    result = []
    for end in sorted(explicit.keys() | derived.keys()):
        candidates = explicit.get(end) or derived[end]
        if len(candidates) == 1:
            result.append(next(iter(candidates)))
    return result


def _admissible(concept_vers, variant, asof):
    recs = []
    for ptype, lst in concept_vers.items():
        for ver in lst:
            if _available(variant, ver, asof):
                recs.append((ptype, QV(ver["period_end"], _value(variant, ver), ver["period_start"])))
    return recs


def _single_quarters(concept_vers, variant, asof):
    recs = _admissible(concept_vers, variant, asof)
    if not recs:
        return []
    return reconstruct_quarterly([r for p, r in recs if p == "annual"],
                                 [r for p, r in recs if p == "ytd"],
                                 [r for p, r in recs if p == "quarter"])


def _latest_instant(concept_vers, variant, asof):
    best = None
    for ptype, lst in concept_vers.items():
        for ver in lst:
            if _available(variant, ver, asof) and (best is None or ver["period_end"] > best["period_end"]):
                best = ver
    return _value(variant, best) if best else None


def _ttm(qv, lag=0):
    if len(qv) < 4 + lag:
        return None
    w = qv[-(4 + lag):len(qv) - lag] if lag else qv[-4:]
    vals = [r.value for r in w]
    if any(v is None for v in vals):
        return None
    for a, b in zip(w, w[1:]):
        if not (80 <= (b.event_time - a.event_time).days <= 105):
            return None
        if b.period_start is not None and b.period_start != a.event_time + timedelta(days=1):
            return None
    return float(sum(vals))


def compute_factors(cv, variant, asof, shares_price_val):
    rev_q = _single_quarters(cv.get(REVENUE, {}), variant, asof)
    ni_q = _single_quarters(cv.get(NET_INCOME, {}), variant, asof)
    cfo_q = _single_quarters(cv.get(CFO, {}), variant, asof)
    assets = _latest_instant(cv.get(TOTAL_ASSETS, {}), variant, asof)
    rev_ttm, ni_ttm, cfo_ttm = _ttm(rev_q), _ttm(ni_q), _ttm(cfo_q)
    rev_ttm_1y = _ttm(rev_q, lag=4)
    out = {f: None for f in FACTORS}
    if len(ni_q) >= 8:
        chg = [ni_q[i].value - ni_q[i - 4].value for i in range(4, len(ni_q))
               if ni_q[i].value is not None and ni_q[i - 4].value is not None
               and 350 <= (ni_q[i].event_time - ni_q[i - 4].event_time).days <= 380]
        if len(chg) >= 4:
            s = np.std(chg[-8:])
            out["earnings_change"] = (chg[-1] / s) if s > 0 else None
    if rev_ttm is not None and rev_ttm_1y not in (None, 0):
        out["revenue_growth"] = rev_ttm / rev_ttm_1y - 1.0
    if ni_ttm is not None and assets not in (None, 0):
        out["profitability"] = ni_ttm / assets
    if ni_ttm is not None and cfo_ttm is not None and assets not in (None, 0):
        out["accruals"] = -((ni_ttm - cfo_ttm) / assets)
    if shares_price_val not in (None, 0):
        ep = ni_ttm / shares_price_val if ni_ttm is not None else None
        sp = rev_ttm / shares_price_val if rev_ttm is not None else None
        out["value_composite"] = ("EPSP", ep, sp)
    return out


# ───────────────────────── statistics (tested) ─────────────────────────
def winsor_z(s):
    s = s.clip(s.quantile(0.01), s.quantile(0.99))
    mu, sd = s.mean(), s.std()
    return (s - mu) / sd if sd and sd > 0 else s * 0.0


def spearman_ic(f, r):
    d = pd.concat([f, r], axis=1).dropna()
    if len(d) < 10:
        return np.nan
    rf, rr = d.iloc[:, 0].rank(), d.iloc[:, 1].rank()
    if rf.std() == 0 or rr.std() == 0:
        return np.nan
    return rf.corr(rr)


def nw_alpha_t(y, x, lags=4):
    y, x = np.asarray(y, float), np.asarray(x, float)
    m = ~(np.isnan(y) | np.isnan(x))
    y, x = y[m], x[m]
    n = len(y)
    if n < 12:
        return np.nan, np.nan
    X = np.column_stack([np.ones(n), x])
    XtXi = np.linalg.inv(X.T @ X)
    beta = XtXi @ X.T @ y
    e = y - X @ beta
    S = (X * e[:, None]).T @ (X * e[:, None])
    for L in range(1, lags + 1):
        w = 1.0 - L / (lags + 1)
        G = (X[L:] * e[L:, None]).T @ (X[:-L] * e[:-L, None])
        S += w * (G + G.T)
    cov = XtXi @ S @ XtXi
    se = math.sqrt(cov[0, 0])
    return beta[0], (beta[0] / se if se > 0 else np.nan)


def block_bootstrap_p(diff, block=6, n=2000, seed=42):
    d = np.asarray(diff, float)
    d = d[~np.isnan(d)]
    if len(d) < 12:
        return np.nan
    rng = np.random.default_rng(seed)
    obs = d.mean()
    boot = np.empty(n)
    for i in range(n):
        idx = []
        while len(idx) < len(d):
            start = rng.integers(0, len(d))
            idx.extend((start + np.arange(rng.geometric(1.0 / block))) % len(d))
        boot[i] = d[np.array(idx[:len(d)])].mean() - obs
    return float((np.abs(boot) >= abs(obs)).mean())


def bh_qvalues(pvals):
    p = np.asarray(pvals, float)
    q = np.full_like(p, np.nan)
    idx = np.where(~np.isnan(p))[0]
    m = len(idx)
    order = idx[np.argsort(p[idx])]
    prev = 1.0
    for rank, j in enumerate(reversed(order), start=1):
        prev = min(prev, p[j] * m / (m - rank + 1))
        q[j] = prev
    return q


# ───────────────────────── main pipeline ─────────────────────────
def run(facts_df, prices, quantile=0.2, *, sessions=None, strict=False, timezone="America/New_York"):
    prices = prices.copy()
    prices.index = pd.to_datetime(prices.index)
    if len(prices) < 2 or prices.index.has_duplicates:
        raise ValueError("Prices require at least two unique formation dates")
    prices = prices.sort_index()
    rets = prices.pct_change(fill_method=None).shift(-1)
    vers = build_versions(facts_df, sessions, strict=strict, timezone=timezone)
    schedule = session_schedule(sessions, timezone)
    closes = {day: closed for day, _, closed in schedule or []}
    tickers = [t for t in prices.columns if t in vers]
    # The final price has no following realized return; it is not a zero-return observation.
    form_dates = list(prices.index[:-1])

    ls = {v: {f: {} for f in FACTORS} for v in VARIANTS}
    ic = {v: {f: [] for f in FACTORS} for v in VARIANTS}
    prev_w = {v: {f: {} for f in FACTORS} for v in VARIANTS}
    turn = {v: {f: [] for f in FACTORS} for v in VARIANTS}
    mkt = {}

    for d in form_dates:
        # The signal cannot see facts published after the price used to form it.
        day = d.tz_convert(timezone).date() if d.tzinfo else d.date()
        if schedule is not None:
            if day not in closes:
                raise ValueError(f"Price date {day} is not in the supplied exchange schedule")
            if d.tzinfo and d != closes[day]:
                raise ValueError("Timezone-aware monthly close labels must match the scheduled close")
            asof = d if d.tzinfo else closes[day]
        else:
            asof = day
        fr = rets.loc[d]
        mkt[d] = fr.reindex(tickers).mean()
        for v in VARIANTS:
            raw = {f: {} for f in FACTORS}
            ep_raw, sp_raw = {}, {}
            for tk in tickers:
                px = prices.at[d, tk]
                if pd.isna(px) or not np.isfinite(fr.get(tk, np.nan)):
                    continue
                sh = _latest_instant(vers[tk].get(SHARES, {}), v, asof)
                fac = compute_factors(vers[tk], v, asof, (sh * px) if sh else None)
                for f in FACTORS:
                    val = fac[f]
                    if f == "value_composite" and isinstance(val, tuple):
                        _, ep, sp = val
                        if ep is not None: ep_raw[tk] = ep
                        if sp is not None: sp_raw[tk] = sp
                    elif f != "value_composite" and val is not None and np.isfinite(val):
                        raw[f][tk] = val
            if ep_raw or sp_raw:
                comp = (winsor_z(pd.Series(ep_raw)).add(winsor_z(pd.Series(sp_raw)), fill_value=0)) / 2.0
                raw["value_composite"] = comp.to_dict()
            for f in FACTORS:
                fser = pd.Series(raw[f])
                if len(fser) < 8:
                    continue
                z = winsor_z(fser)
                r = fr.reindex(z.index)
                ic[v][f].append(spearman_ic(z, r))
                q = z.rank(pct=True)
                longs, shorts = z.index[q >= 1 - quantile], z.index[q <= quantile]
                if len(longs) == 0 or len(shorts) == 0:
                    continue
                w = pd.Series(1.0 / len(longs), index=longs).add(
                    pd.Series(-1.0 / len(shorts), index=shorts), fill_value=0.0)
                ls[v][f][d] = (w * fr.reindex(w.index)).sum()
                pw = prev_w[v][f]
                turn[v][f].append(sum(abs(w.get(k, 0.0) - pw.get(k, 0.0)) for k in set(w.index) | set(pw)) / 2.0)
                prev_w[v][f] = w.to_dict()

    mkt_s = pd.Series(mkt)
    lss = {v: {f: pd.Series(ls[v][f]).sort_index() for f in FACTORS} for v in VARIANTS}
    t1 = {}
    for v in VARIANTS:
        for f in FACTORS:
            s = lss[v][f]
            if len(s) < 12:
                t1[(f, v)] = None; continue
            a, t = nw_alpha_t(s.values, mkt_s.reindex(s.index).values)
            t1[(f, v)] = dict(alpha=a * 12 * 100, t=t,
                              sharpe=(s.mean() / s.std() * math.sqrt(12)) if s.std() > 0 else np.nan,
                              ic=np.nanmean(ic[v][f]) if ic[v][f] else np.nan,
                              turnover=np.nanmean(turn[v][f]) if turn[v][f] else np.nan, n=len(s))
    t2, pAD = {}, []
    for f in FACTORS:
        def dd(v1, v2, k):
            a, b = t1.get((f, v1)), t1.get((f, v2))
            return (a[k] - b[k]) if a and b else np.nan
        common = lss["A"][f].index.intersection(lss["D"][f].index)
        diff = (lss["A"][f].reindex(common) - lss["D"][f].reindex(common)).values if len(common) else np.array([])
        p = block_bootstrap_p(diff) if len(diff) >= 12 else np.nan
        pAD.append(p)
        t2[f] = dict(da_AD=dd("A", "D", "alpha"), ds_AD=dd("A", "D", "sharpe"),
                     da_BC=dd("B", "C", "alpha"), da_CD=dd("C", "D", "alpha"), p=p)
    for f, q in zip(FACTORS, bh_qvalues(pAD)):
        t2[f]["q"] = q
    return t1, t2, len(tickers), str(form_dates[0].date()), str(form_dates[-1].date())


def print_tables(t1, t2, n, d0, d1):
    print(f"\n=== Sample: {n} symbols, {d0}..{d1} ===")
    print("\nE1  factor x variant -> RankIC  CAPMalpha%  NW-t  Sharpe  Turnover")
    print(f"{'factor':18}{'V':>2}{'rankIC':>9}{'alpha%':>9}{'t':>7}{'Sharpe':>8}{'turn':>7}")
    for f in FACTORS:
        for v in VARIANTS:
            m = t1.get((f, v))
            print(f"{f:18}{v:>2}   n/a" if not m else
                  f"{f:18}{v:>2}{m['ic']:9.3f}{m['alpha']:9.2f}{m['t']:7.2f}{m['sharpe']:8.2f}{m['turnover']:7.2f}")
    print("\nE2  factor -> A-D dAlpha  A-D dSharpe  B-C dAlpha  C-D dAlpha  bootP  BH-q")
    print(f"{'factor':18}{'AD_da':>8}{'AD_dS':>8}{'BC_da':>8}{'CD_da':>8}{'p':>8}{'q':>8}")
    for f in FACTORS:
        r = t2[f]
        print(f"{f:18}{r['da_AD']:8.2f}{r['ds_AD']:8.2f}{r['da_BC']:8.2f}{r['da_CD']:8.2f}{r['p']:8.3f}{r['q']:8.3f}")
    print("\nRead E2's A-D column: a positive gap is look-ahead inflation. It should be")
    print("largest for timing-sensitive factors (earnings_change, accruals).")


def make_demo():
    """
    Synthetic panel that deliberately embeds a look-ahead edge.

    Each quarter has an earnings "surprise" that (a) moves reported net income and
    (b) drives the stock's return during the [period_end, filing) window — the run-up
    a naive period-end-dated backtest captures but a strict point-in-time one cannot.
    So the earnings_change factor should show inflated alpha under variant A and a
    much smaller one under variant D. The harness recovers exactly that.
    """
    rng = np.random.default_rng(7)
    syms = [f"S{i:02d}" for i in range(40)]
    months = pd.date_range("2018-01-01", "2023-12-01", freq="MS")
    mret = rng.normal(0.004, 0.05, (len(months), len(syms)))      # base returns
    qtrs = [("01-01", "03-31"), ("04-01", "06-30"), ("07-01", "09-30"), ("10-01", "12-31")]
    rows = []
    for si, s in enumerate(syms):
        base = 1e9 * (1 + 0.3 * si / len(syms))
        g_s = rng.uniform(-0.05, 0.20)                            # per-symbol annual revenue trend (cross-sectional dispersion)
        prev_ni = None
        for y in range(2016, 2024):
            for q, (ms, me) in enumerate(qtrs):
                pend = pd.Timestamp(f"{y}-{me}")
                filed = pend + pd.Timedelta(days=45)              # ~45d filing lag
                surprise = rng.normal(0, 1)
                ni = base * (0.1 + 0.02 * q) * (1 + 0.15 * surprise)
                rev = base * (1 + 0.05 * q) * (1 + g_s) ** (y - 2016)
                for concept, val in [(REVENUE, rev), (NET_INCOME, ni),
                                     (CFO, ni * 0.9), (TOTAL_ASSETS, base * 2)]:
                    pstart = "" if concept == TOTAL_ASSETS else f"{y}-{ms}"
                    rows.append(dict(symbol=s, concept=concept, period_end=pend.date(),
                                     period_start=pstart, filing_date=filed.date(), value=val))
                rows.append(dict(symbol=s, concept=SHARES, period_end=pend.date(),
                                 period_start="", filing_date=filed.date(), value=1e8))
                # inject the leak: surprise drives returns only in [period_end, filing)
                for mi, mdate in enumerate(months):
                    if pend.date() <= mdate.date() < filed.date():
                        mret[mi, si] += 0.05 * surprise
                prev_ni = ni
    px = pd.DataFrame(100 * np.exp(np.cumsum(mret, axis=0)), index=months, columns=syms)
    return pd.DataFrame(rows), px


def main():
    ap = argparse.ArgumentParser(description="A–D point-in-time information-set comparison.")
    ap.add_argument("--facts", help="CSV of filed fundamental versions")
    ap.add_argument("--prices", help="CSV wide monthly close (date + one col per symbol)")
    ap.add_argument("--quantile", type=float, default=0.2, help="long/short tail (0.2 = quintile)")
    ap.add_argument("--sessions", help="Exchange CSV: session,market_open,market_close (timezone-aware)")
    ap.add_argument("--timezone", default="America/New_York", help="Exchange IANA timezone")
    ap.add_argument("--calendar-source", help="Provenance/version of the supplied exchange schedule")
    ap.add_argument("--strict", action="store_true", help="Require session schedule and accepted_at timestamps")
    ap.add_argument("--demo", action="store_true", help="run on a built-in synthetic panel")
    a = ap.parse_args()
    if a.demo:
        facts, prices = make_demo()
    elif a.facts and a.prices:
        facts = pd.read_csv(a.facts)
        prices = pd.read_csv(a.prices, index_col=0)
    else:
        ap.error("provide --facts and --prices, or --demo")
    if a.strict and not a.calendar_source:
        ap.error("--strict requires --calendar-source for schedule provenance")
    try:
        sessions = pd.read_csv(a.sessions) if a.sessions else None
        result = run(facts, prices, quantile=a.quantile, sessions=sessions, strict=a.strict, timezone=a.timezone)
    except (ValueError, KeyError) as exc:
        ap.error(str(exc))
    mode = "STRICT_TIMESTAMP" if a.strict else "SIMPLIFIED_NOT_STRICT_PIT"
    print(f"Time mode: {mode}; timezone={a.timezone}; execution=next session after local disclosure date")
    calendar_label = a.calendar_source or ("supplied schedule, provenance missing" if sessions is not None
                                           else "not supplied; weekdays only, holidays unknown")
    print(f"Calendar source: {calendar_label}")
    if not a.strict:
        print("LIMITATION: date-level/demo alignment is not acceptance-time verification.", file=sys.stderr)
    print_tables(*result)


if __name__ == "__main__":
    main()
