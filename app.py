"""No data left behind dashboard: which countries need help most?

Run from the dashboard folder:
    streamlit run app.py
(after `python build_data.py` has written the data files)

Pages live in app_pages/; shared data, colours and helpers in common.py.
The dashboard must make sense on its own, so it uses plain names and no section numbers.
"""
import streamlit as st

st.set_page_config(page_title="Which countries need help most?", page_icon=":material/public:", layout="wide")

# less empty space between the top navigation and each page's title
st.html("<style>[data-testid='stMainBlockContainer'] { padding-top: 5rem; }</style>")

page = st.navigation(
    [
        st.Page("app_pages/overview.py", title="Overview", icon=":material/public:", default=True),
        st.Page("app_pages/country.py", title="Look up a country", icon=":material/flag:"),
        st.Page("app_pages/groups.py", title="Groups of countries", icon=":material/workspaces:"),
        st.Page("app_pages/explore.py", title="Compare two figures", icon=":material/scatter_plot:"),
        st.Page("app_pages/need_score.py", title="How we measured need", icon=":material/insights:"),
        st.Page("app_pages/checks.py", title="Data checks", icon=":material/fact_check:"),
        st.Page("app_pages/about.py", title="About", icon=":material/info:"),
    ],
    position="top",
)
page.run()
