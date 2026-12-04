"""Client Explorer: find clients and check one client's return against its benchmark.
Extends my Assignment 7 Segment Detail page (its top-10 client table) down to every client."""
import plotly.graph_objects as go
import streamlit as st

from wildcat import metrics as k
from wildcat import ui

c = ui.ctx()
year, snaps = c["year"], c["snaps"]

ui.header("Client Explorer", "Which clients match what I'm looking for, and is a client beating its benchmark?")
clients = k.client_table(snaps[snaps["year"] == year])
ui.stop_if_empty(clients, f"{year}")

# ---------------- Page-specific filters ----------------
f1, f2, f3 = st.columns([2, 2, 1])
risks = sorted(clients["risk_profile"].unique())
risk = f1.multiselect("Risk profile", risks, default=risks, key="ce_risk")
top_m = float(max(1.0, -(-clients["aum"].max() // 1e6)))     # round up to the next $1M
aum_range = f2.slider("Ending AUM range ($M)", 0.0, top_m, (0.0, top_m), step=0.5, format="$%.1fM", key="ce_aum")
exclude = f3.checkbox("Exclude suspect returns", value=True, key="ce_suspect",
                      help="Leaves out clients whose return is flagged is_return_suspect = 1")

view = clients[clients["risk_profile"].isin(risk)
               & clients["aum"].between(aum_range[0] * 1e6, aum_range[1] * 1e6)]
if exclude:
    view = view[view["is_return_suspect"] == 0]
st.caption(f"Page filters: risk profile {'all' if len(risk) == len(risks) else ', '.join(risk) or 'none'} · "
           f"AUM ${aum_range[0]:.1f}M–${aum_range[1]:.1f}M · suspect returns "
           f"{'excluded' if exclude else 'included'}")
if view.empty:
    st.warning("No client matches these filters. Widen the AUM range or add a risk profile.")
    st.stop()

beating = (view["active_alpha_ytd"] > 0).mean()
st.subheader(ui.safe_md(f"{len(view):,} clients with {k.money(view['aum'].sum())}; "
                        f"{beating:.0%} are ahead of their benchmark in {year}"))

out = view.assign(aum_m=view["aum"] / 1e6, ret=view["return_ytd"] * 100, bench=view["benchmark_return_ytd"] * 100,
                  alpha=view["active_alpha_ytd"] * 100, suspect=view["is_return_suspect"] == 1)
st.dataframe(
    out[["client", "client_tier", "risk_profile", "advisor", "region", "benchmark", "aum_m", "ret", "bench", "alpha",
         "suspect"]],
    hide_index=True, width="stretch", height=380,
    column_config={
        "client": "Client", "client_tier": "Tier", "risk_profile": "Risk profile", "advisor": "Advisor",
        "region": "Region", "benchmark": "Benchmark",
        "aum_m": st.column_config.NumberColumn("Ending AUM", format="$%.2fM"),
        "ret": st.column_config.NumberColumn("Return YTD", format="%+.2f%%"),
        "bench": st.column_config.NumberColumn("Benchmark YTD", format="%+.2f%%"),
        "alpha": st.column_config.NumberColumn("Alpha YTD", format="%+.2f%%"),
        "suspect": st.column_config.CheckboxColumn("Suspect return"),
    })
download = view.drop(columns=["client_id"]).rename(columns={"aum": "ending_aum"})
st.download_button("Download this client list (CSV)", download.to_csv(index=False).encode("utf-8"),
                   file_name=f"wildcat_clients_{year}.csv", mime="text/csv", icon=":material/download:")

# ---------------- One client: return vs. benchmark ----------------
st.divider()
pick = st.selectbox("Look at one client (sorted by ending AUM)", list(view["client"]), key="ce_client")
info = view[view["client"] == pick].iloc[0]
hist = snaps[snaps["client_id"] == info["client_id"]]
ytd = hist[hist["year"] == year]

st.subheader(ui.safe_md(
    f"{pick}: {k.pct(info['return_ytd'], 2)} vs. {info['benchmark']} {k.pct(info['benchmark_return_ytd'], 2)} "
    f"in {year} ({'ahead' if info['active_alpha_ytd'] > 0 else 'behind'} by "
    f"{abs(info['active_alpha_ytd']):.2%})"))
st.caption(f"{info['client_tier']} · {info['risk_profile']} · advisor {info['advisor']} ({info['region']}) · "
           f"benchmark {info['benchmark']}")
if info["is_return_suspect"] == 1:
    st.warning("This client's return is flagged as suspect, so it is left out of every alpha KPI in the app.")

d1, d2, d3, d4 = st.columns(4)
d1.metric("Ending AUM", k.money(info["aum"]))
d2.metric("Return YTD", k.pct(info["return_ytd"], 2))
d3.metric("Benchmark YTD", k.pct(info["benchmark_return_ytd"], 2))
d4.metric("Alpha YTD", k.pct(info["active_alpha_ytd"], 2))

left, right = st.columns(2)
fig = go.Figure()
fig.add_scatter(x=ytd["month"], y=ytd["return_ytd"], mode="lines+markers", name="Client",
                line=dict(color=ui.BLUE, width=2))
fig.add_scatter(x=ytd["month"], y=ytd["benchmark_return_ytd"], mode="lines", name=info["benchmark"],
                line=dict(color="#7F7F7F", width=2, dash="dash"))
fig.update_yaxes(tickformat=".0%", gridcolor=ui.GRID, zeroline=True, zerolinecolor="#888888")
left.plotly_chart(ui.style(fig, f"Year-to-date return vs. benchmark, {year}"), width="stretch")

fig = go.Figure(go.Scatter(x=hist["month"], y=hist["aum"], mode="lines", line=dict(color=ui.BLUE, width=2),
                           hovertemplate="%{x|%b %Y}: %{customdata}<extra></extra>",
                           customdata=[k.money(v) for v in hist["aum"]]))
fig.add_vrect(x0=f"{year}-01-01", x1=f"{year}-12-01", fillcolor=ui.BLUE, opacity=0.06, line_width=0)
fig.update_yaxes(**ui.money_ticks(list(hist["aum"]), room=1.05), gridcolor=ui.GRID)
right.plotly_chart(ui.style(fig, f"AUM by month since {hist['month'].min():%b %Y} ({year} shaded)"),
                   width="stretch")
