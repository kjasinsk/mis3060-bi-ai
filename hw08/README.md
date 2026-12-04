# HW8: Wildcat Capital Insights (multi-page Streamlit app)

**App URL:** https://wildcat-capital-insights-kjasinsk.streamlit.app/ (public; opens in an incognito window)

**MIS3060 Business Intelligence with AI · Kaitlyn Jasinski** · extends my Assignment 7 Power BI report and ICE 13

## Pages

| Page | What it answers | Assignment 7 page it replaces or extends |
|---|---|---|
| **Growth Overview** | Where did AUM growth come from: markets or net new money? Which tiers and regions drove it? KPI cards, waterfall, tier and region splits, AUM trend | **Replaces** Page 1, *Growth Drivers* |
| **Advisor Explorer** | How is each advisor doing against the firm? Scorecard for all 25 advisors (AUM, YoY, clients, fee rate, gap vs firm + flag, alpha), sorted fee-gap chart, and a drill into one advisor (KPIs, trend, top 10 clients) | **Extends** Page 2, *Segment Detail* (same KPI strip / trend / top-10 idea, per advisor) |
| **Client Explorer** | Which clients match my filters (risk profile, AUM range, suspect returns), and is one client beating its benchmark? Client list with CSV download and a return-vs-benchmark detail | **Extends** Page 2's top-10 table to every client |
| **About** | KPI definitions, data limitations, and the AI-assisted, audited summary for the managing director | New |

The sidebar filters (Year, Client tier, Region) apply to every page and keep their values when you switch pages. Every page shows a caption with the active filters, and an empty selection shows a warning instead of an error.

## Folder

```
hw08/
├── streamlit_app.py        entry point: page config, cached data load, shared sidebar, st.navigation
├── app_pages/              growth_overview.py · advisor_explorer.py · client_explorer.py · about.py
├── wildcat/
│   ├── data.py             load_tables(), build_monthly() (4,500 rows + alpha parts), client_snapshots()
│   ├── metrics.py          KPI functions, no Streamlit code
│   └── ui.py               shared chart and formatting helpers for the pages
├── tests/test_metrics.py   10 pytest tests
├── conftest.py             empty: lets pytest import wildcat
├── data/wildcat/           the six Wildcat Capital Clean CSVs
├── design/                 Power BI page screenshots, Power BI → Streamlit map, side-by-side image
├── screenshots/            one screenshot per app page (2024, default filters)
├── .streamlit/config.toml  theme (also copied to the repo root for Community Cloud)
├── requirements.txt · .gitignore · spec.md · README.md
└── claude/ai_use_log.md
```

## Run locally and test (from the `hw08` folder)

```
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install pytest
pytest -q                       # 10 passed
streamlit run streamlit_app.py  # opens http://localhost:8501
```

All paths are relative to the code (`wildcat/data.py` goes up one folder to `hw08/data/wildcat`), so it runs on any computer and on Community Cloud.

## Tests

```
$ pytest -q
..........                                                               [100%]
10 passed in 3.83s
```

| Test | Checks |
|---|---|
| `test_monthly_table_shape` | 4,500 rows, no duplicate keys, no missing values (ICE 13 Checkpoint 2a) |
| `test_firm_2024_kpis` | 2024 Ending AUM $12,729,572,078.86, Total Fees $48,714,005.93, Net Flows $77,513,055.26, Effective Fee Rate 45.53 bps, 2,325 clients, Fee Yield 43.15 bps |
| `test_growth_split_2024` | Ending AUM LY $10.64B, AUM YoY 19.58%, Market Change $2,007,087,286.60, Organic Growth 0.728%; flows + market = change |
| `test_tier_split_2024` | Segment: Retail (AUM, net flows, market change, 1,394 clients, fee yield 82.81 bps) and UHNW |
| `test_region_northeast_2024` | Segment: Northeast AUM, net flows, market change |
| `test_trap_ending_aum_is_not_sum_of_months` | **Trap:** summing 2024's monthly AUM gives $135.46B; Ending AUM must be $12.73B (last month only) |
| `test_first_year_has_no_prior_year` | 2020: LY, YoY, market change and organic growth are NaN (not 0), and display as "n/a" |
| `test_alpha_excludes_suspect` | 2024 alpha 1.448% "In line" (A6), not the 1.668% you get with suspect returns; 2022 "Outperforming" |
| `test_alpha_signal_thresholds` | ±2% thresholds, missing = "n/a" |
| `test_money_format` | `-$1.2M` (sign first), `n/a` for NaN/None |

Expected values come from `hw06/reports/measure_reconciliation.csv` (Assignment 6, Power BI = pandas) and `hw07/reports/kpi_reconciliation.csv` (Assignment 7).

## App check: on-screen = Assignment 6 = Power BI (2024, all tiers and regions)

| On-screen number (Growth Overview) | App | Assignment 6 verified value | Assignment 7 Power BI card |
|---|---|---|---|
| Ending AUM | $12.73B | `Ending AUM`, year=2024: 12,729,572,078.86 | $12.73B |
| AUM YoY % (delta under Ending AUM) | +19.6% vs 2023 | `AUM YoY %`, year=2024: 0.19583 | +19.58% YoY |
| Organic Growth Rate | 0.73% | `Organic Growth Rate`, year=2024: 0.007282 | 0.73% |
| Market Change *(extra)* | $2.01B | A7 `Market Change`, year=2024: 2,007,087,286.60 | $2.01B |
| Net Flows *(extra)* | $77.5M | A7 `Net Flows`, year=2024: 77,513,055.26 | $77.51M |

Also matching Power BI Page 2 (UHNW, 2024): 244 clients, fee yield 36.1 bps, alpha +1.41% "In line", top client Amber Sanchez (#1001) $82.39M at +2.66% alpha (Client Explorer shows the same).
Screenshots: `screenshots/01_growth_overview.png` … `04_about.png`. Side by side: `design/side_by_side_growth.png`.

## Code review findings and what I fixed

Review of the whole `hw08/` folder (balances vs. flows, caching, empty states, deployment readiness). Full log in `claude/ai_use_log.md`.

| # | Finding | Decision |
|---|---|---|
| 1 | The AUM trend title said "with a dip in 2022" as fixed text, which is false for some filter combinations | **Fixed:** the title now states the first and last values from the data |
| 2 | Negative advisor net flows showed as `$-0.3M` in the scorecard (printf format puts the sign after `$`) | **Fixed:** column is "Net flows ($M)" with `%+.1f` (`-0.3`) |
| 3 | The alpha card used `st.metric`'s delta for the signal, so "In line" showed a green up arrow | **Fixed:** signal moved into the label, no arrow |
| 4 | The root `.gitignore` ignores `*.csv`, so the data would not be pushed and the deployed app would fail | **Fixed:** `hw08/.gitignore` has `!data/wildcat/*.csv` (checked with `git check-ignore`) |
| 5 | Community Cloud reads the theme only from the repo root | **Fixed:** `.streamlit/config.toml` copied to the repo root |
| 6 | Changing a sidebar filter resets the Client Explorer AUM slider when its range changes | **Won't fix:** it resets to the full range instead of crashing, which is the safe behavior |
| 7 | `fact_transactions.csv` (17 MB) is read in full just for net flows | **Won't fix:** read once and cached; the app loads in a few seconds |

Checked and fine: AUM, clients and alpha always use the last month (`_last_month`), fees and flows are summed, rates are recomputed from sums, `metrics.py` has no Streamlit import, the data is loaded once with `@st.cache_data`, and every page stops with a warning on an empty selection (tested for no tier, no region, 2020, 2022 and HNW + West).

## Known limitations

- Synthetic data (Wildcat Capital Clean, Jan 2020 – Dec 2024).
- Market Change is a residual: it includes fees and other cash movements, not just market returns.
- 2020 has no prior year, so growth numbers show "n/a".
- Suspect returns (3,875 snapshots) are excluded from alpha but their AUM still counts.
- Streamlit has no right-click drill-through; the drills are sidebar filters and `selectbox`es.
- The app sleeps on Community Cloud after inactivity and takes a moment to wake.
