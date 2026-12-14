import streamlit as st

from services.llm_service import start_model_warmup
from ui.application import run_application

st.set_page_config(
    page_title="도언의 작은 안내소",
    page_icon="🌷",
    layout="wide",
    initial_sidebar_state="expanded",
)
start_model_warmup()
run_application()
