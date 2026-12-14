import streamlit as st

from services.usage_log_service import log_usage


def record_optional_usage(
    visitor_id: str,
    event: str,
    namespace: str = "",
    *,
    intent: str = "",
    outcome: str = "",
) -> None:
    if not log_usage(visitor_id, event, namespace, intent=intent, outcome=outcome):
        st.session_state.usage_log_warning = True


def render_usage_warning() -> None:
    if st.session_state.pop("usage_log_warning", False):
        st.warning(
            "익명 로그를 저장하지 못했어요. 대화는 계속할 수 있으니 저장 공간과 파일 권한을 확인해 주세요.",
            title="로그 저장을 확인해 주세요",
        )
