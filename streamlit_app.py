"""Breathing Easier: project showcase and dashboard. Run with:  streamlit run streamlit_app.py"""
import streamlit as st

from app_pages import conclusion, dashboard, data_workflow, journey, model_method, overview, results
from core import dark_mode, ui

st.set_page_config(page_title="Breathing Easier: air-quality forecasts for Indian metros", page_icon=":material/air:", layout="wide")
ui.css()

PAGES = {
    "The project": [
        st.Page(overview.page, title="Overview", icon=":material/home:", url_path="overview", default=True),
        st.Page(data_workflow.page, title="Dataset and workflow", icon=":material/database:", url_path="dataset"),
        st.Page(model_method.page, title="Model and method", icon=":material/account_tree:", url_path="model"),
        st.Page(results.page, title="Results", icon=":material/target:", url_path="results"),
    ],
    "Explore": [st.Page(dashboard.page, title="Insights dashboard", icon=":material/monitoring:", url_path="dashboard")],
    "The story": [
        st.Page(journey.page, title="How we tackled it", icon=":material/route:", url_path="journey"),
        st.Page(conclusion.page, title="Conclusion and future", icon=":material/flag:", url_path="conclusion"),
    ],
}
page = st.navigation(PAGES)
dark_mode.switch([""] + [p.url_path for group in PAGES.values() for p in group if p.url_path])
page.run()

st.divider()
st.caption("Business Analytics course project, MBA Term 2, IIM Jammu. Data: Central Pollution Control Board (CPCB), 2019–2025, one station per city. "
           "A study project, not an official air-quality service.")
