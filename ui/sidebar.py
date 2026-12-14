import sqlite3
from dataclasses import dataclass
from pathlib import Path

import streamlit as st

from services.config import SOURCES
from services.maintenance_service import rebuild_faq_index
from services.usage_log_service import LOG_PATH
from .session import reset_chat
from .usage import record_optional_usage


@dataclass(frozen=True)
class SidebarOptions:
    namespace: str
    log_enabled: bool


def render_sidebar() -> SidebarOptions:
    with st.sidebar:
        st.markdown("## 🧺 안내 메뉴")
        namespace = st.radio(
            "어떤 안내가 필요해?",
            list(SOURCES),
            help="선택한 분야 안에서만 관련 FAQ를 찾아요.",
        )
        st.caption("분야를 먼저 고르고, 궁금한 점을 편하게 적어줘!")

        st.divider()
        st.markdown("### 🌱 기록 설정")
        log_enabled = st.toggle(
            "익명 사용 로그 저장에 동의",
            value=False,
            help=(
                "동의하면 무작위 세션 ID, 시각, 분야, 의도, 답변 결과와 답변 평가만 로컬에 기록해요. "
                "질문·답변 원문과 이름·이메일·IP는 저장하지 않으며, 모델을 자동 재학습하지 않아요."
            ),
        )
        if log_enabled and "usage_session_started" not in st.session_state:
            record_optional_usage(
                st.session_state.visitor_id,
                "session_start",
                namespace,
                outcome="started",
            )
            st.session_state.usage_session_started = True

        with st.expander("로그에 저장되는 내용"):
            st.write("익명 세션 ID, UTC 시각, 분야, 의도, 답변/보류 결과, 답변 평가")
            st.caption(f"파일: {LOG_PATH.relative_to(LOG_PATH.parents[1])} · 직접 삭제할 때까지 보관")
            st.caption("호스팅 서비스는 재시작하면 로컬 로그 파일이 초기화될 수 있어요.")

        st.divider()
        st.markdown("### 🧸 도구 상자")
        st.button(
            "대화 다시 시작",
            icon=":material/refresh:",
            width="stretch",
            on_click=reset_chat,
            args=(namespace,),
        )
        if st.button("CSV와 FAQ 다시 확인", icon=":material/sync:", width="stretch"):
            _refresh_index()

        with st.expander("사용자 안내서"):
            guide_path = Path(__file__).resolve().parents[1] / "USER_GUIDE.md"
            st.markdown(guide_path.read_text(encoding="utf-8"))

    return SidebarOptions(namespace=namespace, log_enabled=log_enabled)


def _refresh_index() -> None:
    try:
        with st.spinner("CSV와 FAQ를 확인하고 있어요…"):
            result = rebuild_faq_index()
        report = result.validation
        cv = report["cross_validation"]
        st.success(
            f"FAQ {result.faq_count}개 갱신 완료 · 5겹 교차검증 "
            f"{cv['correct']}/{cv['total']} ({cv['accuracy']:.1%}) · "
            f"안전 점검 {report['safety_passed']}/{report['safety_total']}"
        )
        if (
            cv["accuracy"] < 0.95
            or report["holdout_accuracy"] < 0.95
            or report["safety_passed"] < report["safety_total"]
        ):
            st.warning("검증 기준에 못 미치는 항목이 있어요. 데이터와 안내 문구를 확인해 주세요.")
        if cv["issues"]:
            with st.expander(f"추가 검토가 필요한 질문 {len(cv['issues'])}개"):
                for issue in cv["issues"]:
                    st.write(
                        f"Fold {issue['fold']} · {issue['intent']} · "
                        f"{issue['reason']}: {issue['question']}"
                    )
    except (sqlite3.Error, OSError, ValueError, KeyError) as exc:
        st.error(f"FAQ를 갱신하지 못했어요. CSV의 열과 답변을 확인해 주세요. ({exc})")
