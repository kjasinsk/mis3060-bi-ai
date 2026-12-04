"""Wildcat Capital data layer for the HW8 Streamlit app (extended from ICE 13 wildcat_data.py).

  1. load_tables()       reads the six CSVs the app uses                          (Power BI: Get Data)
  2. build_monthly()     month x client_tier x advisor table, 4,500 rows          (Power BI: the data model)
  3. client_snapshots()  one row per client per month, for the Client Explorer

No Streamlit here: streamlit_app.py wraps these in @st.cache_data so the raw CSVs are read once.

Business rule: AUM is a BALANCE (add across clients within one month, never across months).
Fees and net flows are FLOWS (add over any period).
"""
from pathlib import Path

import pandas as pd

# data.py sits in hw08/wildcat/, so go up one folder to hw08/ and then into data/wildcat.
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "wildcat"

KEYS = ["month", "client_tier", "advisor_id"]


def load_tables(data_dir=DATA_DIR):
    """Read the six CSVs the app uses. Returns a dictionary keyed by file name (without .csv)."""
    data_dir = Path(data_dir)
    tables = {
        "dim_client": pd.read_csv(data_dir / "dim_client.csv", dtype={"zip_code": str}),
        "dim_advisor": pd.read_csv(data_dir / "dim_advisor.csv"),
        "dim_benchmark": pd.read_csv(data_dir / "dim_benchmark.csv"),
        "fact_portfolio_snapshot": pd.read_csv(data_dir / "fact_portfolio_snapshot.csv",
                                               parse_dates=["snapshot_date"]),
        "fact_fees": pd.read_csv(data_dir / "fact_fees.csv", parse_dates=["fee_date"]),
        "fact_transactions": pd.read_csv(data_dir / "fact_transactions.csv", parse_dates=["txn_date"]),
    }
    adv = tables["dim_advisor"]
    adv["advisor"] = adv["first_name"] + " " + adv["last_name"]
    cli = tables["dim_client"]
    cli["client"] = cli["first_name"] + " " + cli["last_name"] + " (#" + cli["client_id"].astype(str) + ")"
    return tables


def build_monthly(tables):
    """One row per month x client_tier x advisor_id: AUM, clients, fees, fee basis, net flows and alpha parts."""
    tiers = tables["dim_client"][["client_id", "client_tier"]]

    # a. Snapshots: AUM summed across clients WITHIN a month (correct for a balance).
    #    Alpha parts only use rows whose return is NOT flagged as suspect.
    snap = tables["fact_portfolio_snapshot"].merge(tiers, on="client_id", how="left")
    snap["month"] = snap["snapshot_date"]
    ok = snap["is_return_suspect"] == 0
    snap["alpha_num"] = (snap["aum"] * snap["active_alpha_ytd"]).where(ok, 0.0)
    snap["alpha_den"] = snap["aum"].where(ok, 0.0)
    a = snap.groupby(KEYS, as_index=False).agg(ending_aum=("aum", "sum"), clients=("client_id", "nunique"),
                                               alpha_num=("alpha_num", "sum"), alpha_den=("alpha_den", "sum"))

    # b. Fees: fees and the AUM they were charged on
    fees = tables["fact_fees"].merge(tiers, on="client_id", how="left")
    fees["month"] = fees["fee_date"]
    b = fees.groupby(KEYS, as_index=False).agg(fees=("amount", "sum"), fee_basis=("aum_basis", "sum"))

    # c. Transactions: only deposits (+) and withdrawals (-), rolled back to the 1st of the month
    txn = tables["fact_transactions"]
    txn = txn[txn["txn_type"].isin(["Deposit", "Withdrawal"])].merge(tiers, on="client_id", how="left")
    txn["month"] = txn["txn_date"].dt.to_period("M").dt.to_timestamp()
    txn["signed"] = txn["amount"].where(txn["txn_type"] == "Deposit", -txn["amount"])
    c = txn.groupby(KEYS, as_index=False).agg(net_flows=("signed", "sum"))

    # d. Join the three (each is already one row per key, so nothing is double counted)
    monthly = a.merge(b, on=KEYS, how="outer").merge(c, on=KEYS, how="outer")
    num = ["ending_aum", "clients", "fees", "fee_basis", "net_flows", "alpha_num", "alpha_den"]
    monthly[num] = monthly[num].fillna(0)
    monthly["clients"] = monthly["clients"].astype(int)
    monthly = monthly.merge(tables["dim_advisor"][["advisor_id", "advisor", "region"]], on="advisor_id", how="left")
    monthly["year"] = monthly["month"].dt.year
    cols = ["month", "year", "client_tier", "advisor_id", "advisor", "region",
            "ending_aum", "clients", "fees", "fee_basis", "net_flows", "alpha_num", "alpha_den"]
    return monthly[cols].sort_values(KEYS).reset_index(drop=True)


def client_snapshots(tables):
    """One row per client per month: AUM, returns and alpha, with client, tier, risk, advisor, region and benchmark."""
    cli = tables["dim_client"][["client_id", "client", "client_tier", "risk_profile"]]
    adv = tables["dim_advisor"][["advisor_id", "advisor", "region"]]
    bench = tables["dim_benchmark"][["benchmark_id", "name"]].rename(columns={"name": "benchmark"})
    snap = tables["fact_portfolio_snapshot"][["client_id", "advisor_id", "benchmark_id", "snapshot_date", "aum",
                                              "return_ytd", "benchmark_return_ytd", "active_alpha_ytd",
                                              "is_return_suspect"]]
    out = (snap.merge(cli, on="client_id", how="left")
               .merge(adv, on="advisor_id", how="left")
               .merge(bench, on="benchmark_id", how="left")
               .rename(columns={"snapshot_date": "month"}))
    out["year"] = out["month"].dt.year
    out["risk_profile"] = out["risk_profile"].fillna("Unknown")
    cols = ["month", "year", "client_id", "client", "client_tier", "risk_profile", "advisor_id", "advisor", "region",
            "benchmark", "aum", "return_ytd", "benchmark_return_ytd", "active_alpha_ytd", "is_return_suspect"]
    return out[cols].sort_values(["client_id", "month"]).reset_index(drop=True)
