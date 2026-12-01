"""Quick test of wildcat_data.py: prints the monthly table's shape and the 2024 KPIs.
Run it with:  python check_data.py
Compare with Checkpoint 2a (4,500 rows, 11 columns, 0 duplicates, 0 missing) and
Checkpoint 2b (2024: $12.73B, $48.7M, $77.5M, 45.5 bps)."""
import pandas as pd

import wildcat_data as wd

pd.set_option("display.width", 160)
pd.set_option("display.max_columns", 20)

monthly = wd.build_monthly(wd.load_tables())

print("(1) Rows and columns:", f"{monthly.shape[0]:,} rows x {monthly.shape[1]} columns")
print("(2) Columns:", ", ".join(monthly.columns))
print("(3) First five rows:")
print(monthly.head())
print("(4) First month:", monthly["month"].min().date(), "| Last month:", monthly["month"].max().date(),
      "| All on the 1st of a month:", bool((monthly["month"].dt.day == 1).all()))
dups = monthly.duplicated(subset=["month", "client_tier", "advisor_id"]).sum()
print("(5) Rows with the same month, client_tier and advisor_id as another row:", dups)
print("(6) Missing values:", int(monthly.isna().sum().sum()))

y24 = monthly[monthly["year"] == 2024]
print("\n2024, all tiers and regions")
print("  Ending AUM:        ", wd.money(wd.ending_aum(y24)))
print("  Total fees:        ", wd.money(wd.total_fees(y24)))
print("  Net flows:         ", wd.money(wd.net_flows(y24)))
print("  Effective fee rate:", f"{wd.effective_fee_rate_bps(y24):.1f} bps")
