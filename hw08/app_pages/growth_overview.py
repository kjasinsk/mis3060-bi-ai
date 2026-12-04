"""Growth Overview: my Assignment 7 "Growth Drivers" page rebuilt in Streamlit.
Question: where did this year's AUM growth come from: markets or net new money? Which tiers and regions drove it?"""
import math

import plotly.graph_objects as go
import streamlit as st

from wildcat import metrics as k
from wildcat import ui

c = ui.ctx()
year, selected, this_year = c["year"], c["selected"], c["this_year"]

ui.header("Growth Overview", "Where did AUM growth come from: **markets** or **net new money**?")
ui.stop_if_empty(this_year, f"{year}")

g = k.growth_split(selected, year)
has_prior = not math.isnan(g["ending_aum_ly"])
fees, fees_ly = k.total_fees(this_year), k.total_fees(selected[selected["year"] == year - 1])
rate = k.effective_fee_rate_bps(this_year)

# ---------------- Headline + KPI cards ----------------
if has_prior:
    verb = "grew" if g["aum_change"] >= 0 else "fell"
    st.subheader(ui.safe_md(f"In {year}, AUM {verb} {k.money(abs(g['aum_change']))}: "
                            f"markets {ui.signed(g['market_change'])}, net new money {ui.signed(g['net_flows'])}"))
else:
    st.subheader(f"{year} is the first year of data, so there is no prior year to compare with")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Ending AUM", k.money(g["ending_aum"]), ui.delta(g["ending_aum"], g["ending_aum_ly"], year),
          help="AUM in the last month of the year. AUM is a balance, so it is never added across months.")
c2.metric("Net Flows", k.money(g["net_flows"]), help="Deposits minus withdrawals during the year.")
c3.metric("Market Change", k.money(g["market_change"]),
          help="(Ending AUM - Ending AUM last year) - Net Flows. Needs the prior year.")
c4.metric("Organic Growth Rate", k.pct(g["organic_growth_rate"], 2),
          help="Net flows as a share of last year's ending AUM. Needs the prior year.")
c5, c6, _, _ = st.columns(4)
c5.metric("Total Fees", k.money(fees), ui.delta(fees, fees_ly if has_prior else float("nan"), year),
          help="All fees charged during the year (a flow).")
c6.metric("Effective Fee Rate", k.bps(rate),
          help="Fees x 12 x 10,000 / AUM the fees were charged on, recomputed from sums.")

# ---------------- Flows vs. market: firm, tier, region ----------------
if not has_prior:
    st.info(f"The growth split compares a year with the year before, so it starts in {c['all_years'][1]}.")
else:
    flows, mkt, growth = g["net_flows"], g["market_change"], g["aum_change"]
    g1, g2, g3 = st.columns(3)

    if growth > 0:
        t1 = f"Net new money explains {flows / growth:.0%} of the change in AUM;<br>markets explain {mkt / growth:.0%}"
    else:
        t1 = f"AUM fell {k.money(-growth)}:<br>net new money {ui.signed(flows)}, markets {ui.signed(mkt)}"
    bridge = go.Figure(go.Waterfall(
        x=["Net flows", "Market change", "Total"], measure=["relative", "relative", "total"],
        y=[flows, mkt, growth], text=[k.money(v) for v in (flows, mkt, growth)], textposition="outside",
        increasing=dict(marker_color=ui.BLUE), decreasing=dict(marker_color=ui.BLUE),
        totals=dict(marker_color=ui.GREY), connector=dict(line=dict(color=ui.GREY))))
    bridge.update_yaxes(**ui.money_ticks([flows, flows + mkt, growth], room=1.15), gridcolor=ui.GRID)
    g1.plotly_chart(ui.style(bridge, t1), width="stretch")

    def split_chart(split, column, title):
        """Stacked horizontal bars: net flows (accent) + market change (grey), sorted, total labelled."""
        split = split.sort_values("aum_change")          # biggest bar on top
        fig = go.Figure()
        fig.add_bar(y=split[column], x=split["net_flows"], orientation="h", name="Net flows",
                    marker_color=ui.BLUE)
        fig.add_bar(y=split[column], x=split["market_change"], orientation="h", name="Market change",
                    marker_color=ui.GREY)
        fig.add_scatter(y=split[column], x=split["aum_change"], mode="text", showlegend=False, hoverinfo="skip",
                        text=[" " + k.money(v) for v in split["aum_change"]], textposition="middle right")
        ends = list(split["aum_change"])
        ends += list(split["net_flows"].clip(lower=0) + split["market_change"].clip(lower=0))
        ends += list(split["net_flows"].clip(upper=0) + split["market_change"].clip(upper=0))
        fig.update_xaxes(**ui.money_ticks(ends, room=1.3), gridcolor=ui.GRID)
        fig.update_layout(barmode="relative")
        return ui.style(fig, title)

    by_tier = k.growth_split_by(selected, year, "client_tier").dropna(subset=["aum_change"])
    growing = by_tier[by_tier["aum_change"] > 0]
    if growth > 0 and not growing.empty:
        share = growing["net_flows"] / growing["aum_change"]
        top = growing.loc[share.idxmax()]
        t2 = (f"New money matters most for {top['client_tier']} clients:<br>"
              f"{share.max():.0%} of their growth vs. {flows / growth:.0%} overall")
    else:
        worst = by_tier.loc[by_tier["aum_change"].idxmin()]
        t2 = f"{worst['client_tier']} clients lost the most AUM<br>({k.money(-worst['aum_change'])})"
    g2.plotly_chart(split_chart(by_tier, "client_tier", t2), width="stretch")

    by_region = k.growth_split_by(selected, year, "region").dropna(subset=["aum_change"])
    best = by_region.loc[by_region["aum_change"].idxmax()]
    if best["aum_change"] > 0:
        t3 = (f"{best['region']} added the most AUM ({k.money(best['aum_change'])});<br>"
              f"{best['market_change'] / best['aum_change']:.0%} of it from markets")
    else:
        worst = by_region.loc[by_region["aum_change"].idxmin()]
        t3 = f"{worst['region']} lost the most AUM<br>({k.money(-worst['aum_change'])})"
    g3.plotly_chart(split_chart(by_region, "region", t3), width="stretch")

    st.caption("Caveat: Market Change = change in AUM not explained by net flows (Ending AUM - Ending AUM LY - "
               "Net Flows). It mixes investment performance with fees and any other cash effects, so treat it as "
               '"everything except new money," not pure market return.')

# ---------------- AUM trend (all years, selected tiers and regions) ----------------
trend = k.aum_by_month(selected)
first, last = trend["ending_aum"].iloc[0], trend["ending_aum"].iloc[-1]
fig = go.Figure(go.Scatter(x=trend["month"], y=trend["ending_aum"], mode="lines", line=dict(color=ui.BLUE, width=2),
                           hovertemplate="%{x|%b %Y}: %{customdata}<extra></extra>",
                           customdata=[k.money(v) for v in trend["ending_aum"]]))
fig.add_vrect(x0=f"{year}-01-01", x1=f"{year}-12-01", fillcolor=ui.BLUE, opacity=0.06, line_width=0)
fig.update_yaxes(**ui.money_ticks(list(trend["ending_aum"]), room=1.05), title="Ending AUM", gridcolor=ui.GRID)
st.plotly_chart(ui.style(fig, f"AUM went from {k.money(first)} in {trend['month'].iloc[0]:%b %Y} to "
                              f"{k.money(last)} in {trend['month'].iloc[-1]:%b %Y} ({year} shaded)", height=420),
                width="stretch")
