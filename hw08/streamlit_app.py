"""HW8: Wildcat Capital Insights, a multi-page Streamlit app (entry point).

Run it from the hw08 folder:   streamlit run streamlit_app.py

What this file does on every run, top to bottom:
  1. Page config.
  2. Load and aggregate the data ONCE (cached), so pages never re-read the raw CSVs.
  3. Shared sidebar filters (Year, Client tier, Region) stored with key= in st.session_state,
     so they keep their values when you switch pages.
  4. Apply the shared filters in ONE place and hand the result to the pages through st.session_state["ctx"].
  5. st.navigation runs the page you picked.
"""
import streamlit as st

from wildcat import data as wd

st.set_page_config(page_title="Wildcat Capital Insights", page_icon=":bar_chart:", layout="wide")


# ---------------- 2. Load the data once ----------------
@st.cache_data(show_spinner="Loading Wildcat Capital data…")
def get_data():
    """Read the six CSVs once and build the two tables the pages use."""
    tables = wd.load_tables()
    return wd.build_monthly(tables), wd.client_snapshots(tables)


monthly, snapshots = get_data()

# ---------------- 3. Shared sidebar filters (persist across pages) ----------------
all_years = sorted(int(y) for y in monthly["year"].unique())
all_tiers = ["Retail", "HNW", "UHNW"]
all_regions = sorted(monthly["region"].unique())

st.sidebar.header("Filters (all pages)")
year = st.sidebar.selectbox("Year", all_years, index=len(all_years) - 1, key="year")
tiers = st.sidebar.multiselect("Client tier", all_tiers, default=all_tiers, key="tiers")
regions = st.sidebar.multiselect("Region", all_regions, default=all_regions, key="regions")


def describe(chosen, every):
    """'all', 'none', or the chosen items, for the caption."""
    if not chosen:
        return "none"
    return "all" if len(chosen) == len(every) else ", ".join(chosen)


# ---------------- 4. Apply the shared filters: the ONLY place they are applied ----------------
selected = monthly[monthly["client_tier"].isin(tiers) & monthly["region"].isin(regions)]           # all years
selected_snaps = snapshots[snapshots["client_tier"].isin(tiers) & snapshots["region"].isin(regions)]

st.session_state["ctx"] = {
    "year": year, "tiers": tiers, "regions": regions,
    "all_years": all_years, "all_tiers": all_tiers, "all_regions": all_regions,
    "selected": selected,                                   # monthly table, all years (trend charts)
    "this_year": selected[selected["year"] == year],        # KPI cards
    "snaps": selected_snaps,                                # client-month rows, all years
    "caption": (f"Active filters: year {year} · client tier: {describe(tiers, all_tiers)} · "
                f"region: {describe(regions, all_regions)}"),
}
st.sidebar.caption("Data: Wildcat Capital Clean (synthetic), Jan 2020 – Dec 2024.")

# ---------------- 5. Pages ----------------
pages = [
    st.Page("app_pages/growth_overview.py", title="Growth Overview", icon=":material/trending_up:", default=True),
    st.Page("app_pages/advisor_explorer.py", title="Advisor Explorer", icon=":material/badge:"),
    st.Page("app_pages/client_explorer.py", title="Client Explorer", icon=":material/person_search:"),
    st.Page("app_pages/about.py", title="About", icon=":material/info:"),
]
st.navigation(pages).run()
