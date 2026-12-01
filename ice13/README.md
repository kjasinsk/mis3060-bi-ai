# ICE 13: Wildcat Capital KPI app (Streamlit)

Run it from this folder:

```
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python check_data.py      # prints the monthly table checks and the 2024 KPIs
streamlit run app.py      # opens http://localhost:8501
```

| File | What it does |
|---|---|
| `wildcat_data.py` | Data layer: `load_tables()`, `build_monthly()` (4,500 rows = 60 months x 3 tiers x 25 advisors) and one function per KPI (`ending_aum`, `total_fees`, `net_flows`, `effective_fee_rate_bps`, plus `market_change` and `organic_growth_rate` for my Power BI page) |
| `app.py` | The page: sidebar filters (year, tier, region) applied in one place, KPI cards, the three Growth Drivers charts, and the Trend / Fees by tier / Top advisors tabs with a CSV download |
| `check_data.py` | Prints the monthly table checks and the 2024 KPIs |
| `design/powerbi_page.png` | My HW7 Power BI page "Growth Drivers" (2024, all tiers and regions) |
| `design/side_by_side.png` | Power BI page next to the Streamlit app with the same filters |
| `design/app_2024_hnw.png` | The app filtered to 2024, HNW only (caption shows the filters) |

## Checkpoints

| Checkpoint | Expected | App / check_data.py |
|---|---|---|
| 2a | 4,500 rows, 11 columns, 2020-01-01 to 2024-12-01, 0 duplicates, 0 missing | Same |
| 2b / 3 | 2024: $12.73B (+19.6%), $48.7M (+15.0%), $77.5M (+0.0%), 45.5 bps | Same |
| 4 | Trend ends at $12.73B, 2022 dip visible, y-axis from $0 | Same |
| 5 | 2024 HNW: $2.55B, $13.9M, $25.2M, 65.0 bps | Same |
| 5 | 2024 Northeast: $4.53B, $17.5M, $32.2M, 46.2 bps | Same |
| 5 | 2022 all: $9.31B (-7.0%), $42.4M (+8.0%), $75.6M, 45.7 bps | Same |
| 5 | No tier selected: warning; 2020: no % change | Same |
| 6 | Top advisor Jeffery Wagner, $3.18M, 42.1 bps; CSV download; one blue bar with insight title | Same |
| 7 | App equals the Power BI cards for 2024: $12.73B, +19.58% YoY, $77.51M, $2.01B, 0.73%, and the same tier and region splits | Same |

## Task 7: what Streamlit could not copy exactly
- The Power BI slicers sit at the top right of the page; in Streamlit they are in the sidebar (and the sidebar adds a client tier filter).
- Power BI shows "+19.58% YoY" inside the Ending AUM card; Streamlit's `st.metric` shows the change as a small arrow under the value.
- The Power BI drill-through to the Segment Detail page (right-click a tier) has no Streamlit equivalent on one page; the tier filter in the sidebar is the closest option.
- Colors: the app uses one accent (#118DFF) and grey instead of the Power BI navy.
- The app adds two Total Fees / Effective Fee Rate cards and the three ICE tabs under the Power BI layout.

## Task 8 review
Checked: every KPI and chart uses the filtered data (`selected`, `this_year`, `last_year` are made in one place), `ending_aum` only adds AUM within the last month (`aum_by_month` only within each month), loading is cached with `@st.cache_data`, the data path is relative to `wildcat_data.py`, and an empty selection shows a warning and stops.
Real problem found: in a down year (2022) the growth-split chart titles divided by a negative AUM change ("New money explains -11% of AUM growth"). Fixed: those titles now describe the fall. Also rounded the downloaded CSV. All checkpoints re-tested after the fix.

Built with Claude (claude.ai, linked to my PC) rather than Claude Desktop and Claude Code in VS Code; the review above was done the same way.
