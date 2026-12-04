# Power BI → Streamlit map

| Assignment 7 Power BI | HW8 Streamlit |
|---|---|
| Page 1 *Growth Drivers* (`powerbi_page1_growth_drivers.png`) | **Growth Overview** (`../screenshots/01_growth_overview.png`) |
| Page 2 *Segment Detail* drill-through (`powerbi_page2_segment_detail.png`) | **Advisor Explorer** drill (`../screenshots/02_advisor_explorer.png`) and **Client Explorer** (`../screenshots/03_client_explorer.png`) |
| Card | `st.metric` |
| Slicer | sidebar widget with `key=` |
| Bar / waterfall / line chart | Plotly (`go.Bar`, `go.Waterfall`, `go.Scatter`) |
| Table with data bars | `st.dataframe` + `st.column_config` (`ProgressColumn`, `NumberColumn`) |
| Report page | `st.Page` in `st.navigation` |
| DAX measure | function in `wildcat/metrics.py` |
| Dynamic title measure | f-string title built from the metric functions |
| Drill-through | sidebar filter + page `selectbox` |

Full visual-by-visual list with additions and changes: `../spec.md`, section 2.
Side-by-side image: `side_by_side_growth.png`.
