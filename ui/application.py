import sqlite3
from urllib.parse import urlsplit

import streamlit as st

from services.data_service import ensure_index
from services.llm_service import MODEL_NAME, OLLAMA_URL, model_status
from .chat_panel import handle_chat_input, render_chat_history, render_suggestions
from .components import render_domain_card, render_footer, render_header, render_technology_panel
from .session import initialize_session
from .sidebar import render_sidebar
from .usage import render_usage_warning


def run_application() -> None:
    visitor_id = initialize_session()
    sidebar = render_sidebar()
    render_usage_warning()

    model_available, _ = model_status()
    model_host = urlsplit(OLLAMA_URL).hostname or "알 수 없는 서버"
    is_local_model = model_host in {"127.0.0.1", "localhost", "::1"}

    render_header(
        model_name=MODEL_NAME,
        model_available=model_available,
        model_host=model_host,
    )
    render_technology_panel(
        model_name=MODEL_NAME,
        model_available=model_available,
        model_host=model_host,
        is_local_model=is_local_model,
    )
    render_domain_card(sidebar.namespace)
    render_suggestions(sidebar.namespace)
    _ensure_faq_index()

    render_chat_history(
        sidebar.namespace,
        log_enabled=sidebar.log_enabled,
        visitor_id=visitor_id,
    )
    handle_chat_input(
        sidebar.namespace,
        log_enabled=sidebar.log_enabled,
        visitor_id=visitor_id,
    )
    render_footer()


def _ensure_faq_index() -> None:
    try:
        with st.spinner("안내 자료를 준비하고 있어요…"):
            ensure_index()
    except (sqlite3.Error, OSError, ValueError, KeyError) as exc:
        st.error(f"CSV나 FAQ 색인을 확인해 주세요. ({exc})")
        st.stop()
