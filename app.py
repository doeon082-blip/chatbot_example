import random
import uuid
from pathlib import Path
from urllib.parse import urlsplit

import streamlit as st

from services.chat_service import answer_question
from services.config import SOURCES
from services.data_service import build_index, ensure_index
from services.llm_service import MODEL_NAME, OLLAMA_URL, model_status, start_model_warmup
from services.synthetic_service import generate_synthetic
from services.usage_log_service import LOG_PATH, log_usage
from services.validation_service import validate_pipeline
from ui.components import (
    WELCOME_MESSAGES,
    render_chat_message,
    render_header,
    render_suggestions,
    render_technology_panel,
)


def record_answer_feedback(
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


def reset_chat() -> None:
    st.session_state.messages = [{
        "id": uuid.uuid4().hex,
        "role": "assistant",
        "content": random.choice(WELCOME_MESSAGES),
    }]
    st.session_state.pop("pending_prompt", None)


st.set_page_config(
    page_title="도언의 작은 안내소",
    page_icon="🌷",
    layout="wide",
    initial_sidebar_state="expanded",
)
start_model_warmup()

if "visitor_id" not in st.session_state:
    st.session_state.visitor_id = uuid.uuid4().hex

with st.sidebar:
    st.markdown("## 🧺 안내 메뉴")
    selected = st.radio(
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
        log_usage(st.session_state.visitor_id, "session_start", selected, outcome="started")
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
    )
    if st.button("CSV와 FAQ 다시 확인", icon=":material/sync:", width="stretch"):
        try:
            with st.spinner("CSV와 FAQ를 확인하고 있어요…"):
                generate_synthetic()
                count = build_index()
                report = validate_pipeline()
            cv = report["cross_validation"]
            st.success(
                f"FAQ {count}개 갱신 완료 · 5겹 교차검증 {cv['correct']}/{cv['total']} "
                f"({cv['accuracy']:.1%}) · 안전 점검 {report['safety_passed']}/{report['safety_total']}"
            )
            if cv["accuracy"] < 0.95 or report["holdout_accuracy"] < 0.95 or report["safety_passed"] < report["safety_total"]:
                st.warning("검증 기준에 못 미치는 항목이 있어요. 데이터와 안내 문구를 확인해 주세요.")
            if cv["issues"]:
                with st.expander(f"추가 검토가 필요한 질문 {len(cv['issues'])}개"):
                    for issue in cv["issues"]:
                        st.write(f"Fold {issue['fold']} · {issue['intent']} · {issue['reason']}: {issue['question']}")
        except (OSError, ValueError, KeyError) as exc:
            st.error(f"FAQ를 갱신하지 못했어요. CSV의 열과 답변을 확인해 주세요. ({exc})")

    with st.expander("사용자 안내서"):
        guide_path = Path(__file__).with_name("USER_GUIDE.md")
        st.markdown(guide_path.read_text(encoding="utf-8"))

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

with st.container(border=True):
    st.markdown(f"### 🍡 {selected}")
    if selected == "기차 예매 안내":
        st.caption("시간표와 예매 방법을 찾아볼게요. 실제 승차권 예매와 결제는 직접 진행해 주세요.")
    else:
        st.caption("운영 시간, 위치, 예약 방법 같은 학교 장비 안내를 찾아볼게요.")

render_suggestions(selected)

try:
    with st.spinner("안내 자료를 준비하고 있어요…"):
        ensure_index()
except (OSError, ValueError, KeyError) as exc:
    st.error(f"CSV나 FAQ 색인을 확인해 주세요. ({exc})")
    st.stop()

if "messages" not in st.session_state:
    st.session_state.messages = [{
        "id": uuid.uuid4().hex,
        "role": "assistant",
        "content": random.choice(WELCOME_MESSAGES),
    }]

st.markdown("### 💬 도언과 이야기하기")
with st.container(height=560, border=True, key="chat_history", autoscroll=True):
    for index, item in enumerate(st.session_state.messages):
        render_chat_message(
            item,
            index,
            namespace=selected,
            log_enabled=log_enabled,
            visitor_id=st.session_state.visitor_id,
            feedback_callback=record_answer_feedback,
        )

typed_prompt = st.chat_input(
    "예: 장비 운영 시간 알려줘" if selected == "학교 장비 안내" else "예: 부산행 KTX 시간표 알려줘",
    key="chat_prompt",
    max_chars=240,
)
prompt = typed_prompt or st.session_state.pop("pending_prompt", None)
if prompt:
    user_message = {
        "id": uuid.uuid4().hex,
        "role": "user",
        "content": prompt,
        "namespace": selected,
    }
    st.session_state.messages.append(user_message)
    result = answer_question(prompt, selected, history=st.session_state.messages[:-1])
    context_scope = "general_chat" if result.outcome == "general_chat" else "faq"
    user_message["context_scope"] = context_scope
    if log_enabled:
        log_usage(
            st.session_state.visitor_id,
            "question_result",
            selected,
            intent=result.intent or "",
            outcome=result.outcome,
        )
    st.session_state.messages.append({
        "id": uuid.uuid4().hex,
        "role": "assistant",
        "content": result.text,
        "outcome": result.outcome,
        "intent": result.intent or "",
        "links": result.links or [],
        "namespace": selected,
        "context_scope": context_scope,
    })
    st.rerun()

footer_left, footer_right = st.columns([3, 1])
with footer_left:
    st.caption("🐣 안내가 틀릴 수도 있어요. 중요한 내용은 공식 안내처에서 확인해 주세요.")
with footer_right:
    st.caption("© 2026 · MIT License")
with st.expander("MIT 라이선스 전문"):
    license_text = Path(__file__).with_name("LICENSE").read_text(encoding="utf-8")
    st.code(license_text, language=None, wrap_lines=True)
