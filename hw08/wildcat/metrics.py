"""Wildcat Capital KPI functions (the Python version of my Assignment 6 DAX measures).

Every function takes an already-filtered monthly table (from wildcat.data.build_monthly) and returns
one number, a small dict, or a small table. There is NO Streamlit code in this file, so pytest can
call it directly.

Rules (same as ICE 13 and Assignment 6):
  * AUM and clients are BALANCES: take the last month in the selection, never sum across months.
  * Fees and net flows are FLOWS: sum them over the selection.
  * Rates are recomputed from sums, never averaged.
  * The first year (2020) has no prior year, so last-year numbers are NaN (blank), not 0.
"""
import math

import pandas as pd

NAN = float("nan")
ALPHA_OUT = 0.02     # alpha_signal thresholds (same as my Assignment 6 DAX):
ALPHA_LAG = -0.02    # >= +2% Outperforming, <= -2% Lagging, otherwise In line
FEE_GAP_FLAG_BPS = 5  # advisor fee rate more than 5 bps away from the firm gets a flag


def _last_month(df):
    """Rows of the last month in df that has AUM (the balance month)."""
    has_aum = df[df["ending_aum"] > 0]
    if has_aum.empty:
        return has_aum
    return has_aum[has_aum["month"] == has_aum["month"].max()]


def _div(a, b):
    """a / b, or NaN when b is 0 or either side is NaN (like DAX DIVIDE)."""
    if b == 0 or pd.isna(a) or pd.isna(b):
        return NAN
    return float(a) / float(b)


# ---------------- Base measures ----------------

def ending_aum(df):
    """Ending AUM = AUM in the last month of df, summed across clients in that month only (NaN if no data)."""
    last = _last_month(df)
    return NAN if last.empty else float(last["ending_aum"].sum())


def ending_clients(df):
    """Ending clients = distinct clients in the last month with AUM (a balance, like AUM)."""
    last = _last_month(df)
    return 0 if last.empty else int(last["clients"].sum())


def total_fees(df):
    """Total fees = sum of fees charged (a flow)."""
    return float(df["fees"].sum())


def net_flows(df):
    """Net flows = deposits minus withdrawals (a flow; other transaction types are ignored)."""
    return float(df["net_flows"].sum())


def effective_fee_rate_bps(df):
    """Effective fee rate (bps) = fees x 12 x 10,000 / sum of fee aum_basis (recomputed from sums)."""
    return _div(df["fees"].sum() * 12 * 10_000, df["fee_basis"].sum())


def fee_yield_bps(df):
    """Fee yield (bps) = fees x 12 x 10,000 / sum of monthly snapshot AUM."""
    return _div(df["fees"].sum() * 12 * 10_000, df["ending_aum"].sum())


def weighted_alpha(df):
    """AUM-weighted alpha = sum(aum x active_alpha_ytd) / sum(aum) at the last month, suspect returns excluded."""
    last = _last_month(df)
    return NAN if last.empty else _div(last["alpha_num"].sum(), last["alpha_den"].sum())


def alpha_signal(alpha):
    """'Outperforming' if alpha >= +2%, 'Lagging' if alpha <= -2%, else 'In line' ('n/a' when missing)."""
    if alpha is None or pd.isna(alpha):
        return "n/a"
    if alpha >= ALPHA_OUT:
        return "Outperforming"
    if alpha <= ALPHA_LAG:
        return "Lagging"
    return "In line"


# ---------------- Growth split (my Assignment 7 page) ----------------

def growth_split(df, year):
    """Ending AUM, Ending AUM LY, AUM YoY %, Net Flows, Market Change = (AUM - AUM LY) - Net Flows, Organic Growth."""
    this_year, last_year = df[df["year"] == year], df[df["year"] == year - 1]
    aum, aum_ly, flows = ending_aum(this_year), ending_aum(last_year), net_flows(this_year)
    change = aum - aum_ly                       # NaN when there is no prior year
    return {
        "ending_aum": aum,
        "ending_aum_ly": aum_ly,
        "aum_change": change,
        "aum_yoy_pct": _div(change, aum_ly),
        "net_flows": flows,
        "market_change": change - flows,        # NaN stays NaN
        "organic_growth_rate": _div(flows, aum_ly),
    }


def growth_split_by(df, year, column):
    """growth_split() for each value of a column (client_tier or region), one row each."""
    rows = []
    for key in sorted(df[column].dropna().unique()):
        rows.append({column: key, **growth_split(df[df[column] == key], year)})
    return pd.DataFrame(rows)


# ---------------- Small tables for the charts and explorers ----------------

def aum_by_month(df):
    """Ending AUM per month: AUM is added across tiers and advisors WITHIN each month only."""
    return df.groupby("month", as_index=False)["ending_aum"].sum()


def advisor_scorecard(df, year):
    """One row per advisor for a year: ending AUM, YoY, clients, fee rate, gap vs firm (bps), alpha and flags."""
    this_year = df[df["year"] == year]
    firm_rate = effective_fee_rate_bps(this_year)
    rows = []
    for (adv_id, name, region), g in df.groupby(["advisor_id", "advisor", "region"]):
        split = growth_split(g, year)
        cur = g[g["year"] == year]
        if cur.empty:
            continue
        rate = effective_fee_rate_bps(cur)
        alpha = weighted_alpha(cur)
        gap = rate - firm_rate
        if pd.isna(gap) or abs(gap) <= FEE_GAP_FLAG_BPS:
            flag = "In line with firm"
        else:
            flag = "Above firm" if gap > 0 else "Below firm"
        rows.append({"advisor_id": adv_id, "advisor": name, "region": region,
                     "ending_aum": split["ending_aum"], "aum_yoy_pct": split["aum_yoy_pct"],
                     "clients": ending_clients(cur), "net_flows": split["net_flows"],
                     "fee_rate_bps": rate, "gap_vs_firm_bps": gap, "fee_flag": flag,
                     "alpha": alpha, "alpha_signal": alpha_signal(alpha)})
    out = pd.DataFrame(rows)
    return out.sort_values("ending_aum", ascending=False).reset_index(drop=True) if len(out) else out


def client_table(snaps):
    """One row per client at the last month of the selection, with AUM, YTD return, benchmark and alpha."""
    if snaps.empty:
        return snaps
    last = snaps[snaps["month"] == snaps["month"].max()].copy()
    cols = ["client_id", "client", "client_tier", "risk_profile", "advisor", "region", "benchmark", "aum",
            "return_ytd", "benchmark_return_ytd", "active_alpha_ytd", "is_return_suspect"]
    return last[cols].sort_values("aum", ascending=False).reset_index(drop=True)


def top_clients(snaps, n=10):
    """The n largest clients at the last month, with their share of the selection's AUM (suspect alpha blanked)."""
    table = client_table(snaps)
    if table.empty:
        return table
    table["share_of_aum"] = table["aum"] / table["aum"].sum()
    table.loc[table["is_return_suspect"] == 1, "active_alpha_ytd"] = NAN
    return table.head(n).reset_index(drop=True)


# ---------------- Formatting ----------------

def money(x):
    """$12.73B, $48.7M or $512K; negatives as -$1.2M (sign first); NaN or None as 'n/a'."""
    if x is None or (isinstance(x, float) and math.isnan(x)) or pd.isna(x):
        return "n/a"
    sign = "-" if x < 0 else ""
    x = abs(x)
    if x >= 1e9:
        return f"{sign}${x / 1e9:.2f}B"
    if x >= 1e6:
        return f"{sign}${x / 1e6:.1f}M"
    return f"{sign}${x / 1e3:.0f}K"


def pct(x, digits=1):
    """12.3% (or 'n/a' when missing)."""
    return "n/a" if x is None or pd.isna(x) else f"{x:.{digits}%}"


def bps(x):
    """45.5 bps (or 'n/a' when missing)."""
    return "n/a" if x is None or pd.isna(x) else f"{x:.1f} bps"
