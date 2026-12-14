import random
import uuid
from typing import Any

import streamlit as st

from services.config import SOURCES
from .constants import WELCOME_MESSAGES

MAX_CHAT_MESSAGES = 120


def initialize_session() -> str:
    """Create per-visitor state once and return the anonymous session ID."""
    if "visitor_id" not in st.session_state:
        st.session_state.visitor_id = uuid.uuid4().hex
    if "conversations" not in st.session_state:
        st.session_state.conversations = {}
    st.session_state.setdefault("pending_prompts", {})
    st.session_state.pop("pending_prompt", None)
    for namespace in SOURCES:
        if namespace not in st.session_state.conversations:
            st.session_state.conversations[namespace] = [_welcome_message()]
    return st.session_state.visitor_id


def conversation_for(namespace: str) -> list[dict[str, Any]]:
    return st.session_state.conversations[namespace]


def queue_prompt(namespace: str, prompt: str) -> None:
    st.session_state.pending_prompts[namespace] = prompt


def reset_chat(namespace: str) -> None:
    st.session_state.conversations[namespace] = [_welcome_message()]
    st.session_state.pending_prompts.pop(namespace, None)


def trim_conversation(namespace: str) -> None:
    trim_messages(conversation_for(namespace), namespace)


def trim_messages(messages: list[dict[str, Any]], namespace: str) -> bool:
    if len(messages) <= MAX_CHAT_MESSAGES:
        return False
    notice = {
        "id": f"history_notice_{namespace}",
        "role": "assistant",
        "namespace": namespace,
        "context_scope": "history_notice",
        "content": "대화가 길어져 최근 내용만 보여주고 있어. 예전 대화는 답변 문맥에 포함하지 않아.",
    }
    messages[:] = [notice, *messages[-(MAX_CHAT_MESSAGES - 1):]]
    return True


def _welcome_message() -> dict[str, str]:
    return {
        "id": uuid.uuid4().hex,
        "role": "assistant",
        "content": random.choice(WELCOME_MESSAGES),
    }
