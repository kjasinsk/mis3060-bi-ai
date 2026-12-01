# Review (Task 8): the review flagged that in a down year (2022) the chart titles divided by a negative AUM change
# ("New money explains -11% of AUM growth"); I changed them to describe the fall instead. Everything else passed.
"""Wildcat Capital - KPI Overview (ICE 13). Run with:  streamlit run app.py

Every number comes from wildcat_data.py; this file only filters and displays.
The layout follows my HW7 Power BI page "Growth Drivers" (Task 7), with the ICE tabs underneath."""
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import wildcat_data as wd

ACCENT, GREY = "#118DFF", "#C8C8C8"

st.set_page_config(page_title="Wildcat Capital KPIs", layout="wide")
st.title("Wildcat Capital — KPI Overview")


@st.cache_data
def get_monthly():
    """Read the CSVs and build the monthly table ONCE; later reruns (every click) reuse the result."""
    return wd.build_monthly(wd.load_tables())


monthly = get_monthly()

# ---------------- Sidebar filters (Power BI: slicers) ----------------
years = sorted(monthly["year"].unique())
tiers = ["Retail", "HNW", "UHNW"]
regions = sorted(monthly["region"].unique())
with st.sidebar:
    st.header("Filters")
    year = st.selectbox("Year", years, index=len(years) - 1)
    pick_tiers = st.multiselect("Client tier", tiers, default=tiers)
    pick_regions = st.multiselect("Region", regions, default=regions)

# ---------------- The ONE place the data is filtered; everything below reuses these tables ----------------
selected = monthly[monthly["client_tier"].isin(pick_tiers) & monthly["region"].isin(pick_regions)]
this_year = selected[selected["year"] == year]
last_year = selected[selected["year"] == year - 1]
has_prior = not last_year.empty

st.caption(f"Filters: year {year} · tiers: {', '.join(pick_tiers) or 'none'} · "
           f"regions: {', '.join(pick_regions) if len(pick_regions) < len(regions) else 'all'}")
if this_year.empty:
    st.warning("No data for this selection. Pick at least one client tier and one region.")
    st.stop()


def change(now, before):
    """% change vs the prior year for a card, or None (no arrow) when there is no prior year."""
    return f"{now / before - 1:+.1%} vs {year - 1}" if has_prior and before else None


aum_now, aum_before = wd.ending_aum(this_year), wd.ending_aum(last_year)
flows_now = wd.net_flows(this_year)
mkt = wd.market_change(this_year, last_year) if has_prior else None

# ---------------- Headline (Power BI: the insight text box at the top) ----------------
def signed(x):
    return ("+" if x >= 0 else "") + wd.money(x)


if has_prior:
    verb = "grew" if aum_now >= aum_before else "fell"
    st.subheader(f"In {year}, AUM {verb} {wd.money(abs(aum_now - aum_before))}: markets {signed(mkt)}, "
                 f"net new money {signed(flows_now)}")
else:
    st.subheader(f"{year} is the first year in the data, so there is no growth to split yet")

# ---------------- KPI cards (Power BI: the four cards) ----------------
c = st.columns(4)
c[0].metric("Ending AUM", wd.money(aum_now), change(aum_now, aum_before),
            help="AUM in the last month of the year, summed across clients (a balance, never added across months)")
c[1].metric("Net Flows", wd.money(flows_now), change(flows_now, wd.net_flows(last_year)),
            help="Deposits minus withdrawals")
c[2].metric("Market Change", wd.money(mkt) if has_prior else "n/a",
            help="(Ending AUM - Ending AUM last year) - Net Flows")
c[3].metric("Organic Growth Rate", f"{wd.organic_growth_rate(this_year, last_year):.2%}" if has_prior else "n/a",
            help="Net flows / last year's ending AUM")
f = st.columns(4)
f[0].metric("Total Fees", wd.money(wd.total_fees(this_year)),
            change(wd.total_fees(this_year), wd.total_fees(last_year)))
f[1].metric("Effective Fee Rate", f"{wd.effective_fee_rate_bps(this_year):.1f} bps",
            help="Fees x 12 x 10,000 / fee basis, from sums")

# ---------------- The three Power BI charts: total split, by tier, by region ----------------
if has_prior:
    def split_bar(split, column, title):
        split = split.sort_values("aum_change")                               # biggest on top
        fig = go.Figure([go.Bar(y=split[column], x=split["net_flows"], name="Net flows", orientation="h",
                                marker_color=ACCENT),
                         go.Bar(y=split[column], x=split["market_change"], name="Market change", orientation="h",
                                marker_color=GREY, text=[wd.money(v) for v in split["aum_change"]],
                                textposition="outside")])
        fig.update_layout(barmode="relative", title=title, height=330, margin=dict(t=70, l=10, r=10, b=10),
                          legend=dict(orientation="h", y=-0.15), xaxis_tickprefix="$")
        low = min(0.0, split[["net_flows", "market_change"]].min().min())
        fig.update_xaxes(range=[low * 1.1, split["aum_change"].max() * 1.35])   # room for the labels; starts at 0
        return fig

    left, mid, right = st.columns(3)
    share = flows_now / (aum_now - aum_before) if aum_now != aum_before else float("nan")
    wf = go.Figure(go.Waterfall(x=["Net flows", "Market change", "Total"], measure=["relative", "relative", "total"],
                                y=[flows_now, mkt, 0], text=[wd.money(flows_now), wd.money(mkt),
                                                             wd.money(aum_now - aum_before)],
                                increasing_marker_color=ACCENT, decreasing_marker_color=GREY,
                                totals_marker_color=GREY, connector_line_color=GREY))
    if aum_now > aum_before:
        wf_title = f"New money explains {share:.0%} of AUM growth;<br>markets explain {1 - share:.0%}"
    else:                                   # a share of a fall would read as "-11% of growth" (review fix)
        wf_title = f"AUM fell {wd.money(aum_before - aum_now)}:<br>markets {signed(mkt)}, new money {signed(flows_now)}"
    wf.update_layout(title=wf_title, height=330,
                     margin=dict(t=70, l=10, r=10, b=10), yaxis_tickprefix="$", yaxis_rangemode="tozero")
    left.plotly_chart(wf, width="stretch")

    by_tier = wd.growth_split(this_year, last_year, "client_tier")
    grew = by_tier[by_tier["aum_change"] > 0].copy()       # shares only make sense where AUM grew
    if not grew.empty:
        grew["flow_share"] = grew["net_flows"] / grew["aum_change"]
        top_t = grew.loc[grew["flow_share"].idxmax()]
        tier_title = (f"New money matters most for {top_t['client_tier']} clients:<br>"
                      f"{top_t['flow_share']:.0%} of their growth" + (f" vs. {share:.0%} overall" if aum_now > aum_before else ""))
    else:
        worst = by_tier.loc[by_tier["aum_change"].idxmin()]
        tier_title = f"AUM fell in every tier;<br>{worst['client_tier']} fell the most ({wd.money(-worst['aum_change'])})"
    mid.plotly_chart(split_bar(by_tier, "client_tier", tier_title), width="stretch")

    by_region = wd.growth_split(this_year, last_year, "region")
    top_r = by_region.loc[by_region["aum_change"].idxmax()]
    if top_r["aum_change"] > 0:
        region_title = (f"{top_r['region']} added the most AUM ({wd.money(top_r['aum_change'])});<br>"
                        f"{top_r['market_change'] / top_r['aum_change']:.0%} of it from markets")
    else:
        region_title = f"AUM fell in every region;<br>{top_r['region']} fell the least ({wd.money(-top_r['aum_change'])})"
    right.plotly_chart(split_bar(by_region, "region", region_title), width="stretch")
    st.caption("Caveat: Market Change = change in AUM not explained by net flows (Ending AUM - Ending AUM LY - "
               "Net Flows). It mixes investment performance with fees and any other cash effects, so treat it as "
               "\"everything except new money,\" not pure market return.")
else:
    st.info(f"The growth split needs the year before {year}, which is not in the data.")

# ---------------- ICE tabs: Trend, Fees by tier, Top advisors ----------------
tab_trend, tab_fees, tab_adv = st.tabs(["Trend", "Fees by tier", "Top advisors"])

with tab_trend:
    trend = wd.aum_by_month(selected)                       # all years for the selected tiers and regions
    fig = px.line(trend, x="month", y="ending_aum", title="Ending AUM by month (all years)",
                  labels={"month": "", "ending_aum": "Ending AUM"})
    fig.update_traces(line_color=ACCENT, hovertemplate="%{x|%b %Y}: $%{y:,.0f}<extra></extra>")
    fig.update_yaxes(rangemode="tozero", tickprefix="$")
    st.plotly_chart(fig, width="stretch")

with tab_fees:
    fees_tier = wd.fees_by(this_year, "client_tier")
    top_tier = fees_tier.iloc[0]["client_tier"]
    fig = px.bar(fees_tier, x="fees", y="client_tier", orientation="h",
                 title=f"{top_tier} generates the most fees in {year}", labels={"fees": "Total fees", "client_tier": ""},
                 text=[wd.money(v) for v in fees_tier["fees"]])
    fig.update_traces(marker_color=[ACCENT if t == top_tier else GREY for t in fees_tier["client_tier"]])
    fig.update_layout(showlegend=False, yaxis={"categoryorder": "array", "categoryarray": fees_tier["client_tier"][::-1]})
    fig.update_xaxes(tickprefix="$")
    st.plotly_chart(fig, width="stretch")

with tab_adv:
    top = wd.top_advisors(this_year, 10)
    fig = px.bar(top, x="fees", y="advisor", orientation="h",
                 title=f"{top.iloc[0]['advisor']} earns the most fees in {year}",
                 labels={"fees": "Total fees", "advisor": ""}, text=[wd.money(v) for v in top["fees"]])
    fig.update_traces(marker_color=[ACCENT] + [GREY] * (len(top) - 1))
    fig.update_layout(yaxis={"categoryorder": "array", "categoryarray": top["advisor"][::-1]})
    fig.update_xaxes(tickprefix="$")
    st.plotly_chart(fig, width="stretch")
    st.dataframe(top, hide_index=True, width="stretch", column_config={
        "advisor": "Advisor", "region": "Region",
        "fees": st.column_config.NumberColumn("Fees", format="dollar"),
        "fee_rate_bps": st.column_config.NumberColumn("Fee rate (bps)", format="%.1f")})
    st.download_button("Download this table (CSV)",
                       top.round({"fees": 2, "fee_rate_bps": 1}).to_csv(index=False).encode("utf-8"),
                       file_name=f"top_advisors_{year}.csv", mime="text/csv")
