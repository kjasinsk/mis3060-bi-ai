"""Wildcat Capital data layer for the ICE 13 Streamlit dashboard.

The page (app.py) never reads a CSV itself. It calls these functions:
  1. load_tables()      reads the five CSVs we need, with dates as dates        (Power BI: Get Data)
  2. build_monthly()    one small table: month x client_tier x advisor_id        (Power BI: the data model)
  3. KPI functions      each takes an already-filtered monthly table and         (Power BI: DAX measures)
                        returns one number

Business rule to remember: AUM is a BALANCE (a snapshot), so it can be added across clients within one month,
but never across months. Fees and net flows are FLOWS, so they can be added over any period.
"""
from pathlib import Path

import pandas as pd

# The data folder sits next to this file, so the app works on any computer (no C:\Users\... paths).
DATA_DIR = Path(__file__).resolve().parent / "data" / "wildcat"

KEYS = ["month", "client_tier", "advisor_id"]


def load_tables():
    """Read the five CSVs the dashboard uses. Returns a dictionary keyed by file name (without .csv)."""
    tables = {
        "dim_client": pd.read_csv(DATA_DIR / "dim_client.csv"),
        "dim_advisor": pd.read_csv(DATA_DIR / "dim_advisor.csv"),
        "fact_portfolio_snapshot": pd.read_csv(DATA_DIR / "fact_portfolio_snapshot.csv", parse_dates=["snapshot_date"]),
        "fact_fees": pd.read_csv(DATA_DIR / "fact_fees.csv", parse_dates=["fee_date"]),
        "fact_transactions": pd.read_csv(DATA_DIR / "fact_transactions.csv", parse_dates=["txn_date"]),
    }
    adv = tables["dim_advisor"]
    adv["advisor"] = adv["first_name"] + " " + adv["last_name"]
    return tables


def build_monthly(tables):
    """One row per month x client_tier x advisor_id with AUM, clients, fees, fee basis and net flows."""
    tiers = tables["dim_client"][["client_id", "client_tier"]]

    # a. Snapshots: AUM is summed across clients WITHIN a month (correct for a balance)
    snap = tables["fact_portfolio_snapshot"].merge(tiers, on="client_id", how="left")
    snap["month"] = snap["snapshot_date"]
    a = snap.groupby(KEYS, as_index=False).agg(ending_aum=("aum", "sum"), clients=("client_id", "nunique"))

    # b. Fees: fees and the AUM they were charged on
    fees = tables["fact_fees"].merge(tiers, on="client_id", how="left")
    fees["month"] = fees["fee_date"]
    b = fees.groupby(KEYS, as_index=False).agg(fees=("amount", "sum"), fee_basis=("aum_basis", "sum"))

    # c. Transactions: only deposits (+) and withdrawals (-), rolled back to the 1st of the month
    txn = tables["fact_transactions"]
    txn = txn[txn["txn_type"].isin(["Deposit", "Withdrawal"])].merge(tiers, on="client_id", how="left")
    txn["month"] = txn["txn_date"].dt.to_period("M").dt.to_timestamp()       # same date format as a and b
    txn["signed"] = txn["amount"].where(txn["txn_type"] == "Deposit", -txn["amount"])
    c = txn.groupby(KEYS, as_index=False).agg(net_flows=("signed", "sum"))

    # d. Join the three (each is already one row per key, so nothing is double counted)
    monthly = a.merge(b, on=KEYS, how="outer").merge(c, on=KEYS, how="outer")
    num = ["ending_aum", "clients", "fees", "fee_basis", "net_flows"]
    monthly[num] = monthly[num].fillna(0)
    monthly["clients"] = monthly["clients"].astype(int)
    monthly = monthly.merge(tables["dim_advisor"][["advisor_id", "advisor", "region"]], on="advisor_id", how="left")
    monthly["year"] = monthly["month"].dt.year
    cols = ["month", "year", "client_tier", "advisor_id", "advisor", "region",
            "ending_aum", "clients", "fees", "fee_basis", "net_flows"]
    return monthly[cols].sort_values(KEYS).reset_index(drop=True)


# ---------------- KPI functions (one per DAX measure) ----------------

def ending_aum(df):
    """AUM in the LAST month of df that has AUM, summed across clients in that month only. Never across months."""
    has_aum = df[df["ending_aum"] > 0]
    if has_aum.empty:
        return 0.0
    last = has_aum["month"].max()
    return float(has_aum.loc[has_aum["month"] == last, "ending_aum"].sum())


def total_fees(df):
    """Sum of fees (a flow, so adding over months is correct)."""
    return float(df["fees"].sum())


def net_flows(df):
    """Deposits minus withdrawals (a flow)."""
    return float(df["net_flows"].sum())


def effective_fee_rate_bps(df):
    """Annualized fee rate: fees x 12 x 10,000 / fee basis, recomputed from sums (never an average of rates)."""
    basis = df["fee_basis"].sum()
    return float("nan") if basis == 0 else float(df["fees"].sum() * 12 * 10_000 / basis)


def ending_clients(df):
    """Distinct clients in the last month with AUM (a balance, like AUM). Used on the advisor table."""
    has_aum = df[df["ending_aum"] > 0]
    if has_aum.empty:
        return 0
    return int(has_aum.loc[has_aum["month"] == has_aum["month"].max(), "clients"].sum())


# Added for Task 7 (my Power BI Growth Drivers page). They take this year's and last year's filtered tables.

def market_change(this_year, last_year):
    """Change in AUM not explained by net flows: (Ending AUM - Ending AUM last year) - Net Flows.
    Same as the Power BI measure; it mixes investment performance with fees and other cash effects."""
    return ending_aum(this_year) - ending_aum(last_year) - net_flows(this_year)


def organic_growth_rate(this_year, last_year):
    """Net flows as a share of last year's ending AUM (NaN when there is no prior year)."""
    base = ending_aum(last_year)
    return float("nan") if base == 0 else net_flows(this_year) / base


def money(x):
    """$12.73B (billions, 2 decimals), $48.7M (millions, 1 decimal) or $512K (otherwise)."""
    sign = "-" if x < 0 else ""
    x = abs(x)
    if x >= 1e9:
        return f"{sign}${x / 1e9:.2f}B"
    if x >= 1e6:
        return f"{sign}${x / 1e6:.1f}M"
    return f"{sign}${x / 1e3:.0f}K"


# ---------------- Small tables for the charts (same rules as the KPIs above) ----------------

def aum_by_month(df):
    """Ending AUM per month: AUM is added across tiers and advisors WITHIN each month only."""
    return df.groupby("month", as_index=False)["ending_aum"].sum()


def fees_by(df, column):
    """Total fees per value of a column (e.g., client_tier), largest first."""
    return df.groupby(column, as_index=False)["fees"].sum().sort_values("fees", ascending=False)


def top_advisors(df, n=10):
    """The n advisors with the most fees, with the fee rate recomputed from sums (same formula as above)."""
    rows = [{"advisor": name, "region": g["region"].iloc[0], "fees": total_fees(g),
             "fee_rate_bps": effective_fee_rate_bps(g)} for name, g in df.groupby("advisor")]
    return pd.DataFrame(rows).sort_values("fees", ascending=False).head(n).reset_index(drop=True)


def growth_split(this_year, last_year, column):
    """Net flows and market change per value of a column (client_tier or region), using the KPI functions."""
    rows = []
    for key in sorted(set(this_year[column]) | set(last_year[column])):
        cur, prev = this_year[this_year[column] == key], last_year[last_year[column] == key]
        rows.append({column: key, "net_flows": net_flows(cur), "market_change": market_change(cur, prev),
                     "aum_change": ending_aum(cur) - ending_aum(prev)})
    return pd.DataFrame(rows)
