"""About: KPI definitions, data limitations, and the audited AI-assisted summary (static text, no API calls)."""
import streamlit as st

from wildcat import metrics as k
from wildcat import ui

ui.header("About this app", "What the numbers mean, what the data can't tell you, and a summary for the managing "
                            "director.")

st.subheader("Pages")
st.markdown("""
| Page | Question it answers | From my Assignment 7 report |
|---|---|---|
| **Growth Overview** | Where did AUM growth come from: markets or net new money? Which tiers and regions drove it? | Rebuilds Page 1, *Growth Drivers* |
| **Advisor Explorer** | How is each advisor doing against the firm, and who are their biggest clients? | New: Power BI had no advisor page |
| **Client Explorer** | Which clients match my filters, and is one client beating its benchmark? | Extends Page 2, *Segment Detail* (its top-10 table) to every client |
""")

st.subheader("KPI definitions")
st.markdown(f"""
| KPI | Definition | Type | Function in `wildcat/metrics.py` |
|---|---|---|---|
| Ending AUM | AUM in the **last month** of the selection, added across clients in that month only | Balance | `ending_aum` |
| Ending clients | Distinct clients in the last month with AUM | Balance | `ending_clients` |
| Net flows | Deposits − withdrawals (dividends, buys, sells and fees are not flows) | Flow | `net_flows` |
| Total fees | Sum of fees charged | Flow | `total_fees` |
| Effective fee rate | Fees × 12 × 10,000 ÷ Σ fee `aum_basis` (bps) | Rate from sums | `effective_fee_rate_bps` |
| Fee yield | Fees × 12 × 10,000 ÷ Σ monthly AUM (bps) | Rate from sums | `fee_yield_bps` |
| AUM YoY % | (Ending AUM − Ending AUM last year) ÷ Ending AUM last year | Rate from balances | `growth_split` |
| Market change | (Ending AUM − Ending AUM last year) − Net flows | Residual | `growth_split` |
| Organic growth rate | Net flows ÷ Ending AUM last year | Rate | `growth_split` |
| AUM-weighted alpha | Σ(AUM × alpha YTD) ÷ Σ AUM at the last month, **suspect returns excluded** | Rate from sums | `weighted_alpha` |
| Alpha signal | ≥ +{k.ALPHA_OUT:.0%} Outperforming · ≤ {k.ALPHA_LAG:.0%} Lagging · otherwise In line | Label | `alpha_signal` |
| Advisor fee flag | Advisor fee rate more than {k.FEE_GAP_FLAG_BPS} bps above or below the firm's | Label | `advisor_scorecard` |
""")

st.subheader("Data limitations")
st.markdown("""
- **Synthetic data.** Wildcat Capital is a made-up firm (the course's Clean dataset, Jan 2020 – Dec 2024). The
  numbers are realistic in shape but describe no real clients.
- **Market change is a residual.** It is everything that net flows don't explain, so it mixes investment returns with
  fees taken out of accounts and any other cash movements. It is not a clean measure of client returns.
- **The first year has no prior year.** 2020 shows *n/a* for YoY, market change and organic growth (not zero).
- **Suspect returns.** 3,875 of 129,547 client-month snapshots (148 of 2,325 clients in Dec 2024) have
  `is_return_suspect = 1`. They are left out of every alpha number. Their AUM still counts in AUM and fees.
- **Advisor = advisor on the snapshot.** Region comes from that advisor, the same path as my Power BI model.
- **Unknown risk profile.** 75 clients have no risk profile in the data; the Client Explorer labels them *Unknown*.
""")

st.subheader("Summary for the managing director, 2024")
st.info("**AI-assisted and audited.** Claude drafted this from my verified 2024 numbers (pasted, not computed by "
        "Claude). I edited it and checked every number against my metric functions and tests (table below). "
        "The text is static; the app makes no AI calls.", icon=":material/fact_check:")
st.markdown(ui.safe_md("""
Wildcat Capital ended 2024 with **$12.73B** in assets under management, up **$2.08B (+19.6%)** from $10.64B a year
earlier. Markets did almost all of the work: market change added **$2.01B**, about **96%** of the increase, while net
new money added only **$77.5M**, an organic growth rate of **0.73%**. UHNW clients drove the dollars, adding $1.58B
with less than 1% from new money. Retail is the exception: $44.2M of net flows made up about half of its $85.7M gain.
The Northeast added the most AUM ($735M). The firm earned **$48.7M** in fees at an effective rate of **45.5 bps**,
and clients were **1.45%** ahead of their benchmarks on an AUM-weighted basis ("In line"), with suspect returns
left out. The takeaway: 2024 growth was market-driven. If markets flatten, growth will depend on new money, which is
under 1% of last year's AUM.
"""))

st.markdown("**Audit table**: every number in the summary → the function that computes it → the test or "
            "reconciliation row that checks it.")
st.markdown(ui.safe_md("""
| # | Number | Metric function | Checked by |
|---|---|---|---|
| 1 | $12.73B ending AUM | `ending_aum` | `test_firm_2024_kpis` · Assignment 6 `Ending AUM, year=2024` |
| 2 | +$2.08B, +19.6%, from $10.64B | `growth_split` (`aum_change`, `aum_yoy_pct`, `ending_aum_ly`) | `test_growth_split_2024` · A6 `AUM YoY %`, `Ending AUM LY` |
| 3 | $2.01B market change (96%) | `growth_split` (`market_change`) | `test_growth_split_2024` · A7 `Market Change, year=2024` |
| 4 | $77.5M net flows | `net_flows` | `test_firm_2024_kpis` · A7 `Net Flows, year=2024` |
| 5 | 0.73% organic growth | `growth_split` (`organic_growth_rate`) | `test_growth_split_2024` · A7 `Organic Growth Rate` |
| 6 | UHNW +$1.58B, < 1% from new money | `growth_split_by(..., "client_tier")` | `test_tier_split_2024` · A7 `tier=UHNW` rows |
| 7 | Retail $44.2M of $85.7M | `growth_split_by(..., "client_tier")` | `test_tier_split_2024` · A7 `tier=Retail` rows |
| 8 | Northeast +$735M | `growth_split_by(..., "region")` | `test_region_northeast_2024` · A7 `region=Northeast` rows |
| 9 | $48.7M fees | `total_fees` | `test_firm_2024_kpis` · ICE 13 Checkpoint 2b |
| 10 | 45.5 bps effective fee rate | `effective_fee_rate_bps` | `test_firm_2024_kpis` · ICE 13 Checkpoint 2b |
| 11 | 1.45% alpha, "In line", suspect excluded | `weighted_alpha`, `alpha_signal` | `test_alpha_excludes_suspect` · A6 `AUM-Weighted Alpha, year=2024` |
| 12 | Under 1% of last year's AUM | `growth_split` (`organic_growth_rate`) | same as #5 |
"""))
