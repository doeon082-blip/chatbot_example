import random
import uuid

import streamlit as st

from services.config import SOURCES
from .constants import WELCOME_MESSAGES


def initialize_session() -> str:
    """Create per-visitor state once and return the anonymous session ID."""
    if "visitor_id" not in st.session_state:
        st.session_state.visitor_id = uuid.uuid4().hex
    if "conversations" not in st.session_state:
        st.session_state.conversations = {}
    for namespace in SOURCES:
        st.session_state.conversations.setdefault(namespace, [_welcome_message()])
    return st.session_state.visitor_id


def conversation_for(namespace: str) -> list[dict[str, str]]:
    return st.session_state.conversations[namespace]


def reset_chat(namespace: str) -> None:
    st.session_state.conversations[namespace] = [_welcome_message()]
    st.session_state.pop("pending_prompt", None)


def _welcome_message() -> dict[str, str]:
    return {
        "id": uuid.uuid4().hex,
        "role": "assistant",
        "content": random.choice(WELCOME_MESSAGES),
    }
