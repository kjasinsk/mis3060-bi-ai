"""Tests for wildcat/metrics.py against my verified Assignment 6/7 numbers.
Run from the hw08 folder:  pytest -q
Expected values come from hw06/reports/measure_reconciliation.csv and hw07/reports/kpi_reconciliation.csv
(Power BI = pandas on every row) and the ICE 13 Checkpoint 2b values."""
import math

import pytest

from wildcat import data as wd
from wildcat import metrics as k

MONEY = 0.01      # same tolerance as my Assignment 6/7 reconciliations ($0.01)
RATE = 1e-4       # 0.0001 for ratios


@pytest.fixture(scope="module")
def monthly():
    return wd.build_monthly(wd.load_tables())


def year(df, y):
    return df[df["year"] == y]


def test_monthly_table_shape(monthly):
    """ICE 13 Checkpoint 2a: 60 months x 3 tiers x 25 advisors, no duplicate keys, no missing values."""
    assert monthly.shape[0] == 4_500
    assert not monthly.duplicated(subset=wd.KEYS).any()
    assert monthly.isna().sum().sum() == 0


def test_firm_2024_kpis(monthly):
    """2024 firm level (ICE 13 Checkpoint 2b): $12.73B, $48.7M, $77.5M, 45.5 bps."""
    y24 = year(monthly, 2024)
    assert k.ending_aum(y24) == pytest.approx(12_729_572_078.86, abs=MONEY)
    assert k.total_fees(y24) == pytest.approx(48_714_005.93, abs=MONEY)
    assert k.net_flows(y24) == pytest.approx(77_513_055.26, abs=MONEY)
    assert k.effective_fee_rate_bps(y24) == pytest.approx(45.53, abs=0.01)
    assert k.ending_clients(y24) == 2_325
    assert k.fee_yield_bps(y24) == pytest.approx(43.1543441090408, abs=RATE)


def test_growth_split_2024(monthly):
    """2024 growth split = Assignment 7 Page 1 cards: Market Change $2.01B, Organic Growth 0.73%."""
    g = k.growth_split(monthly, 2024)
    assert g["ending_aum_ly"] == pytest.approx(10_644_971_737.00, abs=MONEY)
    assert g["aum_yoy_pct"] == pytest.approx(0.19582957976434, abs=RATE)
    assert g["market_change"] == pytest.approx(2_007_087_286.60, abs=MONEY)
    assert g["organic_growth_rate"] == pytest.approx(0.00728165909455434, abs=RATE)
    # the two parts add back to the change in AUM
    assert g["net_flows"] + g["market_change"] == pytest.approx(g["aum_change"], abs=MONEY)


def test_tier_split_2024(monthly):
    """One segment: Retail and UHNW 2024 (Assignment 7 reconciliation rows; Retail also matches A6 Page 2)."""
    retail = monthly[monthly["client_tier"] == "Retail"]
    g = k.growth_split(retail, 2024)
    assert g["ending_aum"] == pytest.approx(533_452_497.89, abs=MONEY)
    assert g["net_flows"] == pytest.approx(44_184_047.61, abs=MONEY)
    assert g["market_change"] == pytest.approx(41_472_801.61, abs=MONEY)
    assert k.ending_clients(year(retail, 2024)) == 1_394
    assert k.fee_yield_bps(year(retail, 2024)) == pytest.approx(82.8105364654355, abs=RATE)

    by_tier = k.growth_split_by(monthly, 2024, "client_tier").set_index("client_tier")
    assert by_tier.loc["UHNW", "ending_aum"] == pytest.approx(9_647_598_426.64, abs=MONEY)
    assert by_tier.loc["UHNW", "market_change"] == pytest.approx(1_572_474_887.34, abs=MONEY)


def test_region_northeast_2024(monthly):
    """One region: Northeast 2024 (Assignment 7 reconciliation rows)."""
    g = k.growth_split(monthly[monthly["region"] == "Northeast"], 2024)
    assert g["ending_aum"] == pytest.approx(4_530_738_631.38, abs=MONEY)
    assert g["net_flows"] == pytest.approx(32_200_393.44, abs=MONEY)
    assert g["market_change"] == pytest.approx(703_081_496.10, abs=MONEY)


def test_trap_ending_aum_is_not_sum_of_months(monthly):
    """Trap: AUM is a balance. Adding 12 months of 2024 AUM gives $135.46B, about 10.6x the real $12.73B."""
    y24 = year(monthly, 2024)
    naive = y24["ending_aum"].sum()
    assert naive == pytest.approx(135_459_843_783.73, abs=MONEY)      # A6 "AUM (naive SUM)", year=2024
    assert k.ending_aum(y24) != pytest.approx(naive)
    assert k.ending_aum(y24) == pytest.approx(y24.loc[y24["month"] == y24["month"].max(), "ending_aum"].sum())


def test_first_year_has_no_prior_year(monthly):
    """2020 is the first year: last-year values are NaN (no prior year), not zero."""
    g = k.growth_split(monthly, 2020)
    assert g["ending_aum"] == pytest.approx(8_130_190_789.37, abs=MONEY)
    for key in ["ending_aum_ly", "aum_change", "aum_yoy_pct", "market_change", "organic_growth_rate"]:
        assert math.isnan(g[key]), key
    assert k.money(g["market_change"]) == "n/a"


def test_alpha_excludes_suspect(monthly):
    """AUM-weighted alpha leaves out suspect returns: 2024 = 1.45% (A6), not the 1.67% you get if you include them."""
    y24 = year(monthly, 2024)
    alpha = k.weighted_alpha(y24)
    assert alpha == pytest.approx(0.0144799468005643, abs=RATE)
    assert k.alpha_signal(alpha) == "In line"
    assert k.weighted_alpha(year(monthly, 2022)) == pytest.approx(0.0284940699108153, abs=RATE)
    assert k.alpha_signal(k.weighted_alpha(year(monthly, 2022))) == "Outperforming"

    snap = wd.load_tables()["fact_portfolio_snapshot"]
    dec = snap[snap["snapshot_date"] == "2024-12-01"]
    with_suspect = (dec["aum"] * dec["active_alpha_ytd"]).sum() / dec["aum"].sum()
    assert with_suspect == pytest.approx(0.0166784, abs=RATE)
    assert alpha != pytest.approx(with_suspect, abs=RATE)


def test_alpha_signal_thresholds():
    """Alpha signal: >= +2% Outperforming, <= -2% Lagging, otherwise In line; missing = n/a."""
    assert k.alpha_signal(0.02) == "Outperforming"
    assert k.alpha_signal(-0.02) == "Lagging"
    assert k.alpha_signal(0.0199) == "In line"
    assert k.alpha_signal(float("nan")) == "n/a"


def test_money_format():
    """money(): sign first for negatives, n/a for missing values."""
    assert k.money(12_729_572_078.86) == "$12.73B"
    assert k.money(48_714_005.93) == "$48.7M"
    assert k.money(-1_234_567) == "-$1.2M"
    assert k.money(-777_700_000) == "-$777.7M"
    assert k.money(512_000) == "$512K"
    assert k.money(float("nan")) == "n/a"
    assert k.money(None) == "n/a"
