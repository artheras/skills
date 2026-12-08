"""Regression guard for the bundled A–D point-in-time harness.

The skill instructs the agent to *run* information_set_compare.py, so its output
contract matters as much as its math. These tests lock in three properties that
were verified by hand and are easy to silently regress:

  1. --demo runs cleanly — no numpy RuntimeWarning flood (degenerate-factor IC).
  2. The documented CSV interface (--facts/--prices) is byte-identical to the
     in-memory --demo path — date parsing, empty period_start, ingestion.
  3. The look-ahead leak is actually detected: the earnings factor's A–D alpha
     gap is large and significant, while a no-leak factor shows ~no gap.

Pandas/numpy are optional in this repo; skip cleanly where they are absent.
"""
import io
import warnings
from contextlib import redirect_stdout

import pytest

pd = pytest.importorskip("pandas")
np = pytest.importorskip("numpy")

import information_set_compare as m  # noqa: E402  (after importorskip)


def _capture_run(facts, prices):
    buf = io.StringIO()
    with redirect_stdout(buf):
        m.print_tables(*m.run(facts, prices))
    return buf.getvalue()


def test_demo_emits_no_runtime_warnings():
    facts, prices = m.make_demo()
    with warnings.catch_warnings():
        warnings.simplefilter("error", RuntimeWarning)
        # Must not raise: a degenerate-factor IC used to divide by a zero stddev.
        _capture_run(facts, prices)


def test_csv_path_matches_in_memory(tmp_path):
    facts, prices = m.make_demo()
    in_memory = _capture_run(facts, prices)

    facts_csv = tmp_path / "facts.csv"
    prices_csv = tmp_path / "prices.csv"
    facts.to_csv(facts_csv, index=False)
    prices.to_csv(prices_csv)

    facts2 = pd.read_csv(facts_csv)
    prices2 = pd.read_csv(prices_csv, index_col=0)
    from_csv = _capture_run(facts2, prices2)

    assert from_csv == in_memory, "documented CSV interface diverged from --demo"


def test_lookahead_is_detected_and_no_false_positive():
    facts, prices = m.make_demo()
    t1, t2, *_ = m.run(facts, prices)

    # Injected leak: earnings factor must show a large, significant A–D gap.
    ec = t2["earnings_change"]
    # Formation now uses the actual price date, not future month-end facts.
    # The corrected demo still has a large injected leak, without that extra inflation.
    assert ec["da_AD"] > 25.0, f"look-ahead under-detected: A-D={ec['da_AD']:.1f}"
    assert ec["q"] < 0.01, f"look-ahead not significant: q={ec['q']:.3f}"

    # No leak tied to revenue growth: A–D gap must be ~0 (no false positive).
    rg = t2["revenue_growth"]
    assert abs(rg["da_AD"]) < 5.0, f"false-positive leak on revenue_growth: A-D={rg['da_AD']:.1f}"


def test_earnings_alpha_collapses_under_pit():
    t1, *_ = m.run(*m.make_demo())
    naive = t1[("earnings_change", "A")]   # period-end dated, revised values
    strict = t1[("earnings_change", "D")]  # tradable PIT
    assert naive["alpha"] > 30.0, "naive variant should show inflated alpha"
    assert abs(strict["alpha"]) < 0.2 * naive["alpha"], "PIT alignment should remove most injected alpha"


def _schedule():
    return pd.DataFrame([
        {'session': day, 'market_open': day + 'T09:30:00-05:00',
         'market_close': day + ('T13:00:00-05:00' if day == '2026-12-24' else 'T16:00:00-05:00')}
        for day in ['2026-12-23', '2026-12-24', '2026-12-28', '2026-12-29']
    ])


def _fact(accepted='2026-12-24T16:05:00-05:00'):
    return {'symbol': 'S', 'concept': m.TOTAL_ASSETS, 'period_end': '2026-09-30',
            'period_start': '', 'filing_date': '2026-12-24', 'accepted_at': accepted, 'value': 100}


def _version(fact=None, **kwargs):
    versions = m.build_versions(pd.DataFrame([fact or _fact()]), **kwargs)
    return versions['S'][m.TOTAL_ASSETS]['instant'][0]


def test_exchange_holiday_is_skipped_and_timestamp_is_preserved():
    ver = _version(sessions=_schedule(), strict=True)
    assert str(ver['tradable']) == '2026-12-28'
    assert ver['public_time'] == pd.Timestamp('2026-12-24T21:05:00Z')
    assert ver['tradable_time'] == pd.Timestamp('2026-12-28T14:30:00Z')


def test_weekend_disclosure_uses_first_following_session_not_tuesday():
    fact = _fact('2026-12-26T10:00:00-05:00')
    fact['filing_date'] = '2026-12-26'
    assert str(_version(fact, sessions=_schedule(), strict=True)['tradable']) == '2026-12-28'
    assert str(_version(fact)['tradable']) == '2026-12-28'


def test_utc_timestamp_uses_exchange_local_date():
    ver = _version(_fact('2026-12-25T01:00:00Z'), sessions=_schedule(), strict=True)
    assert str(ver['filing']) == '2026-12-24'
    assert str(ver['tradable']) == '2026-12-28'


def test_after_early_close_is_unavailable_at_that_close():
    ver = _version(_fact('2026-12-24T13:05:00-05:00'), sessions=_schedule(), strict=True)
    assert not m._available('C', ver, pd.Timestamp('2026-12-24T18:00:00Z'))
    assert not m._available('D', ver, pd.Timestamp('2026-12-28T14:29:59Z'))
    assert m._available('D', ver, pd.Timestamp('2026-12-28T14:30:00Z'))


def test_preopen_release_still_obeys_declared_next_session_policy():
    ver = _version(_fact('2026-12-24T08:00:00-05:00'), sessions=_schedule(), strict=True)
    assert str(ver['tradable']) == '2026-12-28'


@pytest.mark.parametrize('accepted', [None, '', '2026-12-24T16:05:00'])
def test_strict_mode_rejects_missing_or_naive_acceptance(accepted):
    with pytest.raises(ValueError, match='accepted_at'):
        _version(_fact(accepted), sessions=_schedule(), strict=True)


def test_strict_mode_requires_schedule_and_sufficient_coverage():
    with pytest.raises(ValueError, match='schedule'):
        _version(strict=True)
    fact = _fact('2026-12-30T10:00:00-05:00')
    fact['filing_date'] = '2026-12-30'
    with pytest.raises(ValueError, match='no session after'):
        _version(fact, sessions=_schedule(), strict=True)


@pytest.mark.parametrize('breakage', ['duplicate', 'naive', 'reversed'])
def test_invalid_exchange_schedule_fails_closed(breakage):
    schedule = _schedule()
    if breakage == 'duplicate':
        schedule = pd.concat([schedule, schedule.iloc[:1]])
    elif breakage == 'naive':
        schedule.loc[0, 'market_open'] = '2026-12-23T09:30:00'
    else:
        schedule.loc[0, 'market_open'] = '2026-12-23T19:30:00-05:00'
    with pytest.raises(ValueError):
        _version(sessions=schedule, strict=True)


def test_same_date_revisions_are_ordered_by_actual_acceptance_time():
    later = {**_fact('2026-12-24T12:00:00-05:00'), 'value': 200}
    earlier = {**_fact('2026-12-24T09:00:00-05:00'), 'value': 100}
    versions = m.build_versions(pd.DataFrame([later, earlier]), _schedule(), strict=True)
    ver = versions['S'][m.TOTAL_ASSETS]['instant'][0]
    assert ver['original'] == 100
    assert ver['latest'] == 200


def test_formation_never_uses_later_facts_in_the_same_month(monkeypatch):
    fact = {**_fact('2026-01-15T10:00:00-05:00'), 'filing_date': '2026-01-15'}
    prices = pd.DataFrame({'S': [100., 110., 120.]}, index=pd.to_datetime(['2026-01-01', '2026-02-01', '2026-03-01']))
    observed = []
    def capture(cv, variant, asof, shares_price_val):
        if variant == 'D':
            observed.append(m._latest_instant(cv[m.TOTAL_ASSETS], variant, asof))
        return {name: None for name in m.FACTORS}
    monkeypatch.setattr(m, 'compute_factors', capture)
    m.run(pd.DataFrame([fact]), prices)
    assert observed[0] is None
    assert observed[1] == 100


def test_no_future_price_does_not_create_a_zero_return_month(monkeypatch):
    fact = {**_fact('2026-01-15T10:00:00-05:00'), 'filing_date': '2026-01-15'}
    prices = pd.DataFrame({'S': [100., 110., 120.]}, index=pd.to_datetime(['2026-01-01', '2026-02-01', '2026-03-01']))
    seen = []
    def capture(cv, variant, asof, shares_price_val):
        seen.append(asof)
        return {name: None for name in m.FACTORS}
    monkeypatch.setattr(m, 'compute_factors', capture)
    m.run(pd.DataFrame([fact]), prices)
    assert {str(day) for day in seen} == {'2026-01-01', '2026-02-01'}


def test_missing_prices_are_not_forward_filled_into_returns(monkeypatch):
    fact = {**_fact('2026-01-15T10:00:00-05:00'), 'filing_date': '2026-01-15'}
    prices = pd.DataFrame({'S': [100., np.nan, 120.]}, index=pd.to_datetime(['2026-01-01', '2026-02-01', '2026-03-01']))
    seen = []
    monkeypatch.setattr(m, 'compute_factors', lambda *args: seen.append(args))
    m.run(pd.DataFrame([fact]), prices)
    assert seen == []


def test_strict_cli_requires_calendar_provenance(tmp_path):
    import subprocess
    import sys
    from pathlib import Path
    result = subprocess.run([sys.executable, str(Path(m.__file__)), '--demo', '--strict'],
                            text=True, capture_output=True)
    assert result.returncode != 0
    assert '--calendar-source' in result.stderr
    assert 'STRICT_TIMESTAMP' not in result.stdout


def test_timezone_aware_close_cannot_be_mislabeled_after_the_actual_close():
    prices = pd.DataFrame({'S': [100., 110.]},
                          index=pd.to_datetime(['2026-12-24T20:00:00Z', '2026-12-28T21:00:00Z']))
    with pytest.raises(ValueError, match='scheduled close'):
        m.run(pd.DataFrame([_fact()]), prices, sessions=_schedule(), strict=True)


def test_annual_fact_is_not_a_revision_of_quarter_with_same_end_date():
    quarter = {
        **_fact("2026-12-24T09:00:00-05:00"), "concept": m.REVENUE,
        "period_start": "2026-07-01", "value": 25,
    }
    annual = {
        **quarter, "period_start": "2025-10-01", "value": 100,
        "accepted_at": "2026-12-24T12:00:00-05:00",
    }

    # Both facts have the same date and concept, but cover different periods.
    versions = m.build_versions(pd.DataFrame([annual, quarter]), _schedule(), strict=True)
    periods = versions["S"][m.REVENUE]
    assert periods["quarter"][0]["original"] == periods["quarter"][0]["latest"] == 25
    assert periods["annual"][0]["original"] == periods["annual"][0]["latest"] == 100
    assert m._single_quarters(periods, "A", pd.Timestamp("2026-12-25").date())[0].value == 25


def _fiscal_quarters(*rows):
    facts = pd.DataFrame([
        {"symbol": "S", "concept": m.REVENUE,
         "period_start": start, "period_end": end, "filing_date": filed, "value": value}
        for start, end, filed, value in rows
    ])
    versions = m.build_versions(facts)["S"][m.REVENUE]
    return m._single_quarters(versions, "C", pd.Timestamp("2026-09-01").date())


def test_fiscal_year_crosses_new_year_without_mixing_cumulative_totals():
    actual = _fiscal_quarters(
        ("2024-10-01", "2024-12-31", "2025-02-01", 15),
        ("2024-10-01", "2025-03-31", "2025-05-01", 35),
        ("2024-10-01", "2025-06-30", "2025-08-01", 60),
        ("2024-10-01", "2025-09-30", "2025-11-01", 100),
    )
    assert [r.value for r in actual] == [15, 20, 25, 40]
    assert m._ttm(actual) == 100


def test_missing_prefix_does_not_turn_ytd_into_a_quarter():
    actual = _fiscal_quarters(
        ("2025-01-01", "2025-06-30", "2025-08-01", 45),
        ("2025-01-01", "2025-12-31", "2026-02-01", 100),
        ("2025-07-01", "2025-09-30", "2025-11-01", 30),
    )
    assert [r.value for r in actual] == [30]


def test_explicit_quarter_wins_and_is_not_its_fiscal_year_prefix():
    actual = _fiscal_quarters(
        ("2025-04-01", "2025-06-30", "2025-08-01", 23),
        ("2025-01-01", "2025-06-30", "2025-08-01", 48),
        ("2025-01-01", "2025-09-30", "2025-11-01", 72),
    )
    assert [r.value for r in actual] == [23, 24]


def test_trailing_total_requires_nonoverlapping_fiscal_quarters():
    actual = _fiscal_quarters(
        ("2025-01-01", "2025-03-31", "2025-05-01", 15),
        ("2025-03-24", "2025-06-30", "2025-08-01", 20),
        ("2025-07-01", "2025-09-30", "2025-11-01", 25),
        ("2025-10-01", "2025-12-31", "2026-02-01", 40),
    )
    assert len(actual) == 4
    assert m._ttm(actual) is None
