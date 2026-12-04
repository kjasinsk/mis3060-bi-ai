# HW8 App Spec: Wildcat Capital Insights

**MIS3060 · Kaitlyn Jasinski** · extends my Assignment 7 Power BI report ("Where did 2024 growth come from?")

Managing director's request: *"Give us one app where we can see how the firm, each advisor and each client is doing — and trust the numbers."*

## 1. Users and questions

| Page | Who opens it | The one question it answers |
|---|---|---|
| **Growth Overview** | Managing director (10 seconds, in a meeting) | Where did this year's AUM growth come from: markets or net new money, and which tiers and regions drove it? |
| **Advisor Explorer** | Managing director and team leads | How is each advisor doing against the firm, and who are an advisor's biggest clients? |
| **Client Explorer** | Advisors | Which clients match what I'm looking for, and is this client beating its benchmark? |
| **About** | Anyone who doubts a number | What does each KPI mean, what can't the data tell me, and where did the summary's numbers come from? |

## 2. Design from Power BI

Screenshots of my Assignment 7 pages are in `design/`:
`powerbi_page1_growth_drivers.png` and `powerbi_page2_segment_detail.png`.
`design/side_by_side_growth.png` puts Page 1 next to the Streamlit Growth Overview with the same filters.

### Page 1, Growth Drivers → Growth Overview

| Power BI visual | Streamlit element | Same / added / changed |
|---|---|---|
| Report page | `st.Page("app_pages/growth_overview.py")` (default page) | Same |
| Year slicer, region slicer (top right) | Sidebar `selectbox` (Year) and `multiselect` (Region) | **Changed:** in the sidebar so they work on every page; **added** a Client tier filter (Power BI used cross-filtering/drill-through for tiers) |
| Dynamic headline ("In 2024, AUM grew $2.08B: …") | `st.subheader` built from `growth_split()` | Same wording |
| 4 cards: Ending AUM + YoY, Net Flows, Market Change, Organic Growth | 4 × `st.metric` (YoY shown as the delta) | Same numbers; **changed:** YoY is the small arrow under the value instead of text in the card |
| — | 2 more `st.metric`: Total Fees, Effective Fee Rate | **Added** (from ICE 13) |
| Waterfall: net flows + market change = total | Plotly `go.Waterfall` | Same, insight title kept dynamic |
| Stacked bar by tier | Plotly horizontal stacked bar (`barmode="relative"`) | Same, sorted, total labelled |
| Stacked bar by region | Same chart type | Same |
| Caveat text box | `st.caption` | Same text |
| — | AUM trend line (all years, selected year shaded) | **Added** (Page 2 had a trend only for one tier; this is firm level and respects all filters) |
| Navy accent | One accent `#118DFF` + grey | **Changed:** matches the app theme |

### Page 2, Segment Detail (drill-through on tier) → Advisor Explorer + Client Explorer

| Power BI visual | Streamlit element | Same / added / changed |
|---|---|---|
| Drill-through (right-click a tier) | Sidebar Client tier filter + `selectbox` drills | **Changed:** Streamlit has no right-click drill-through; filters persist across pages instead |
| KPI strip: Ending AUM, clients, avg AUM, fee yield, alpha + signal | `st.metric` row for the selected advisor (AUM, clients, net flows, fee rate vs firm, alpha + signal) | **Changed:** per advisor instead of per tier |
| Month-end AUM line | Plotly line for the advisor (and one for the client) | Same idea |
| Top 10 clients table (AUM, share, alpha) | `st.dataframe` + `st.column_config` (advisor's top 10) | Same columns; suspect alpha shown blank |
| — | Advisor scorecard for all 25 advisors with gap vs firm and a flag, plus a sorted gap chart | **Added** |
| — | Client list with page filters (risk profile, AUM range, exclude suspect returns) and `st.download_button` (CSV) | **Added** |
| — | One-client view: YTD return vs. benchmark line chart | **Added** (uses `dim_benchmark`, new in HW8) |
| — | `tests/test_metrics.py` (pytest) | **Added**: the numbers are tested, not just reconciled once |

## 3. Data plan

| Page | Table(s) | Grain |
|---|---|---|
| Growth Overview | `build_monthly()` | month × client tier × advisor (4,500 rows) |
| Advisor Explorer | `build_monthly()` for the scorecard and KPIs; `client_snapshots()` for the top-10 table | monthly table; client × month |
| Client Explorer | `client_snapshots()` | client × month (129,547 rows) |
| About | none (static text) | — |

**Balances** (take the last month in the selection, never sum across months): `ending_aum`, `clients`, the alpha parts `alpha_num` / `alpha_den`, and per-client `aum`, `return_ytd`, `benchmark_return_ytd`, `active_alpha_ytd` (these are year-to-date, so the December value is the year's value).

**Flows** (sum over the selection): `fees`, `fee_basis`, `net_flows` (Deposits − Withdrawals only).

**Rates** are recomputed from sums: effective fee rate, fee yield, AUM YoY %, organic growth rate, AUM-weighted alpha.

## 4. Shared state

| Filter | Where | Stored as |
|---|---|---|
| Year | Sidebar, all pages | `st.session_state["year"]` (`key="year"`) |
| Client tier | Sidebar, all pages | `st.session_state["tiers"]` |
| Region | Sidebar, all pages | `st.session_state["regions"]` |
| Advisor drill | Advisor Explorer only | `key="advisor_pick"` |
| Risk profile, AUM range, exclude suspect returns | Client Explorer only | `key="ce_risk"`, `"ce_aum"`, `"ce_suspect"` |
| Client drill | Client Explorer only | `key="ce_client"` |

The sidebar is built in `streamlit_app.py`, which runs before every page, so the three shared filters keep their values when you switch pages. The filters are applied in one place there, and the pages read the result from `st.session_state["ctx"]`.
