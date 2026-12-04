"""Advisor Explorer: how is each advisor doing, and who are an advisor's biggest clients?
Extends my Assignment 7 report (Power BI had no advisor page; this replaces right-clicking and filtering)."""
import plotly.graph_objects as go
import streamlit as st

from wildcat import metrics as k
from wildcat import ui

c = ui.ctx()
year, selected, this_year, snaps = c["year"], c["selected"], c["this_year"], c["snaps"]

ui.header("Advisor Explorer", "How is each advisor doing against the firm, and who are their biggest clients?")
ui.stop_if_empty(this_year, f"{year}")

card = k.advisor_scorecard(selected, year)
ui.stop_if_empty(card, "any advisor")
firm_rate = k.effective_fee_rate_bps(this_year)
flagged = card[card["fee_flag"] != "In line with firm"]

# ---------------- Scorecard ----------------
st.subheader(ui.safe_md(
    f"{len(card)} advisors manage {k.money(card['ending_aum'].sum())}; "
    f"{len(flagged)} {'charges' if len(flagged) == 1 else 'charge'} more than {k.FEE_GAP_FLAG_BPS} bps away from the firm's {k.bps(firm_rate)}"))

table = card.assign(ending_aum_m=card["ending_aum"] / 1e6, aum_yoy=card["aum_yoy_pct"] * 100,
                    alpha_pct=card["alpha"] * 100, net_flows_m=card["net_flows"] / 1e6)
st.dataframe(
    table[["advisor", "region", "ending_aum_m", "aum_yoy", "clients", "net_flows_m", "fee_rate_bps",
           "gap_vs_firm_bps", "fee_flag", "alpha_pct", "alpha_signal"]],
    hide_index=True, width="stretch",
    column_config={
        "advisor": st.column_config.TextColumn("Advisor"),
        "region": st.column_config.TextColumn("Region"),
        "ending_aum_m": st.column_config.ProgressColumn(
            "Ending AUM", format="$%.1fM", min_value=0, max_value=float(table["ending_aum_m"].max()),
            help="AUM in the last month of the year (a balance)"),
        "aum_yoy": st.column_config.NumberColumn("AUM YoY", format="%+.1f%%"),
        "clients": st.column_config.NumberColumn("Clients", format="%d"),
        "net_flows_m": st.column_config.NumberColumn("Net flows ($M)", format="%+.1f",
                                                    help="Deposits minus withdrawals, in $ millions"),
        "fee_rate_bps": st.column_config.NumberColumn("Fee rate", format="%.1f bps",
                                                      help="Effective fee rate, recomputed from sums"),
        "gap_vs_firm_bps": st.column_config.NumberColumn("Gap vs firm", format="%+.1f bps",
                                                         help=f"Advisor fee rate minus the firm's {k.bps(firm_rate)}"),
        "fee_flag": st.column_config.TextColumn("Fee flag", help=f"Flagged when the gap is more than "
                                                                 f"{k.FEE_GAP_FLAG_BPS} bps either way"),
        "alpha_pct": st.column_config.NumberColumn("Alpha", format="%+.2f%%",
                                                   help="AUM-weighted alpha at year end, suspect returns excluded"),
        "alpha_signal": st.column_config.TextColumn("Alpha signal", help="≥ +2% Outperforming, ≤ -2% Lagging"),
    },
)

# Fee gap chart: sorted from zero, the flagged advisors in the accent color
gap = card.sort_values("gap_vs_firm_bps")
fig = go.Figure(go.Bar(
    y=gap["advisor"], x=gap["gap_vs_firm_bps"], orientation="h",
    marker_color=[ui.BLUE if f != "In line with firm" else ui.GREY for f in gap["fee_flag"]],
    text=[f"{v:+.1f}" for v in gap["gap_vs_firm_bps"]], textposition="outside"))
fig.add_vline(x=0, line_color="#888888")
top_gap = card.loc[card["gap_vs_firm_bps"].abs().idxmax()]
fig.update_xaxes(title="Fee rate minus firm (bps)", gridcolor=ui.GRID)
st.plotly_chart(ui.style(fig, f"{top_gap['advisor']} is furthest from the firm's fee rate "
                              f"({top_gap['gap_vs_firm_bps']:+.1f} bps); flagged advisors in blue",
                         height=max(380, 22 * len(gap) + 120)), width="stretch")

# ---------------- Drill into one advisor ----------------
st.divider()
names = list(card["advisor"])
pick = st.selectbox("Drill into an advisor (sorted by ending AUM)", names, key="advisor_pick")
row = card[card["advisor"] == pick].iloc[0]
adv_all = selected[selected["advisor"] == pick]
adv_year = adv_all[adv_all["year"] == year]
split = k.growth_split(adv_all, year)

st.subheader(ui.safe_md(f"{pick} ({row['region']}): {k.money(row['ending_aum'])} across {row['clients']} clients, "
                        f"{row['alpha_signal'].lower()} vs. benchmarks"))
m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("Ending AUM", k.money(split["ending_aum"]), ui.delta(split["ending_aum"], split["ending_aum_ly"], year))
m2.metric("Clients", f"{row['clients']:,}")
m3.metric("Net flows", k.money(split["net_flows"]))
m4.metric("Fee rate", k.bps(row["fee_rate_bps"]), f"{row['gap_vs_firm_bps']:+.1f} bps vs firm",
          delta_color="off")
m5.metric(f"AUM-weighted alpha ({row['alpha_signal']})", f"{row['alpha']:+.2%}",
          help="Suspect returns excluded. ≥ +2% Outperforming, ≤ -2% Lagging")

left, right = st.columns([1, 1])
trend = k.aum_by_month(adv_all)
fig = go.Figure(go.Scatter(x=trend["month"], y=trend["ending_aum"], mode="lines", line=dict(color=ui.BLUE, width=2),
                           hovertemplate="%{x|%b %Y}: %{customdata}<extra></extra>",
                           customdata=[k.money(v) for v in trend["ending_aum"]]))
fig.add_vrect(x0=f"{year}-01-01", x1=f"{year}-12-01", fillcolor=ui.BLUE, opacity=0.06, line_width=0)
fig.update_yaxes(**ui.money_ticks(list(trend["ending_aum"]), room=1.05), gridcolor=ui.GRID)
left.plotly_chart(ui.style(fig, f"{pick}'s AUM by month: {split['aum_yoy_pct']:+.1%} in {year}" if split["aum_yoy_pct"] == split["aum_yoy_pct"]
                           else f"{pick}'s AUM by month"),
                  width="stretch")

top = k.top_clients(snaps[(snaps["advisor"] == pick) & (snaps["year"] == year)], n=10)
with right:
    if top.empty:
        st.info("No client snapshots for this advisor with these filters.")
    else:
        st.markdown(ui.safe_md(f"**Top 10 clients: {top['share_of_aum'].sum():.0%} of {pick}'s AUM**"))
        st.dataframe(
            top.assign(aum_m=top["aum"] / 1e6, share=top["share_of_aum"] * 100, alpha=top["active_alpha_ytd"] * 100)
               [["client", "client_tier", "aum_m", "share", "alpha"]],
            hide_index=True, width="stretch",
            column_config={
                "client": "Client", "client_tier": "Tier",
                "aum_m": st.column_config.NumberColumn("Ending AUM", format="$%.2fM"),
                "share": st.column_config.NumberColumn("Share of advisor AUM", format="%.1f%%"),
                "alpha": st.column_config.NumberColumn("Alpha YTD", format="%+.2f%%",
                                                       help="Blank when the return is flagged as suspect"),
            })
