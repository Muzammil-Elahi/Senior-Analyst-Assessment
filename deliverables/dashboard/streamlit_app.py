"""Run from this folder (so the theme in .streamlit loads):  streamlit run streamlit_app.py"""
import streamlit as st

st.set_page_config(page_title="Ontario youth crime and retail risk", page_icon=":material/storefront:", layout="wide")
page = st.navigation({
    "Overview": [st.Page("app_pages/retail_exposure.py", title="Retail exposure", icon=":material/storefront:", default=True)],
    "Drivers of crime": [
        st.Page("app_pages/drivers.py", title="What drives cases", icon=":material/query_stats:"),
        st.Page("app_pages/youth_act.py", title="Youth act offences", icon=":material/balance:"),
        st.Page("app_pages/models.py", title="Small models", icon=":material/function:"),
    ],
    "After a case is filed": [
        st.Page("app_pages/trial_rate.py", title="Trial rate", icon=":material/gavel:"),
        st.Page("app_pages/case_journey.py", title="Case journey", icon=":material/route:"),
        st.Page("app_pages/court_comparison.py", title="Courts compared", icon=":material/account_balance:"),
    ],
    "Notes": [st.Page("app_pages/data_notes.py", title="Data notes", icon=":material/fact_check:")],
}, position="top")
page.run()
