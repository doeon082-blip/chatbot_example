from uuid import uuid4

import streamlit as st

from services.chat_service import answer_question
from services.usage_log_service import log_usage
from .constants import SUGGESTED_QUESTIONS
from .session import conversation_for


def render_suggestions(namespace: str) -> None:
    st.markdown("### 🍓 이렇게 물어볼 수 있어요")
    st.caption("질문 카드를 누르면 채팅창에 바로 물어봐요.")
    columns = st.columns(3)
    for index, (column, prompt) in enumerate(zip(columns, SUGGESTED_QUESTIONS[namespace])):
        with column:
            with st.container(border=True):
                st.markdown(f"**{prompt}**")
                if st.button(
                    "이 질문하기",
                    key=f"sample_{namespace}_{index}",
                    icon=":material/chat_bubble_outline:",
                    width="stretch",
                ):
                    st.session_state.pending_prompt = prompt


def render_chat_history(
    namespace: str,
    *,
    log_enabled: bool,
    visitor_id: str,
) -> None:
    st.markdown("### 💬 도언과 이야기하기")
    with st.container(height=560, border=True, key="chat_history", autoscroll=True):
        for index, message in enumerate(conversation_for(namespace)):
            _render_message(
                message,
                index,
                namespace=namespace,
                log_enabled=log_enabled,
                visitor_id=visitor_id,
            )


def handle_chat_input(namespace: str, *, log_enabled: bool, visitor_id: str) -> None:
    placeholder = (
        "예: 장비 운영 시간 알려줘"
        if namespace == "학교 장비 안내"
        else "예: 부산행 KTX 시간표 알려줘"
    )
    typed_prompt = st.chat_input(placeholder, key=f"chat_prompt_{namespace}", max_chars=240)
    prompt = typed_prompt or st.session_state.pop("pending_prompt", None)
    if not prompt:
        return

    user_message = {
        "id": uuid4().hex,
        "role": "user",
        "content": prompt,
        "namespace": namespace,
    }
    messages = conversation_for(namespace)
    messages.append(user_message)
    result = answer_question(prompt, namespace, history=messages[:-1])
    context_scope = "general_chat" if result.outcome == "general_chat" else "faq"
    user_message["context_scope"] = context_scope

    if log_enabled:
        log_usage(
            visitor_id,
            "question_result",
            namespace,
            intent=result.intent or "",
            outcome=result.outcome,
        )
    messages.append({
        "id": uuid4().hex,
        "role": "assistant",
        "content": result.text,
        "outcome": result.outcome,
        "intent": result.intent or "",
        "links": result.links or [],
        "namespace": namespace,
        "context_scope": context_scope,
    })
    st.rerun()


def _render_message(
    message: dict,
    index: int,
    *,
    namespace: str,
    log_enabled: bool,
    visitor_id: str,
) -> None:
    avatar = "🐰" if message["role"] == "assistant" else None
    with st.chat_message(message["role"], avatar=avatar):
        if message["role"] != "assistant":
            st.write(message["content"])
            return

        st.code(message["content"], language=None, wrap_lines=True)
        _render_help_links(message, index)
        if message.get("outcome") and message.get("id") and log_enabled:
            st.feedback(
                "thumbs",
                key=f"feedback_{message['id']}",
                on_change=_record_answer_feedback,
                args=(message["id"], message.get("namespace", namespace), visitor_id, message.get("intent", "")),
            )


def _render_help_links(message: dict, index: int) -> None:
    if not message.get("links"):
        return
    st.caption("🌼 더 확인하고 싶다면")
    message_id = message.get("id", f"history_{index}")
    for link_index, link in enumerate(message["links"]):
        st.link_button(
            link["label"],
            link["url"],
            key=f"help_{message_id}_{link_index}",
        )


def _record_answer_feedback(
    message_id: str,
    namespace: str,
    visitor_id: str,
    intent: str,
) -> None:
    rating = st.session_state.get(f"feedback_{message_id}")
    if rating is None:
        return
    log_usage(
        visitor_id,
        "answer_feedback",
        namespace,
        intent=intent,
        outcome="helpful" if rating == 1 else "not_helpful",
    )
