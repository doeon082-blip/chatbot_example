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

st.set_page_config(page_title="도언의 작은 안내소", page_icon="🌱", layout="centered")
start_model_warmup()

st.title("🌱 도언의 작은 안내소")
st.caption("안녕! 나는 18살 도언이야. 궁금한 걸 편하게 물어봐!")
st.markdown("🧸  ·  🌼  ·  🐰  ·  🍀")
st.info("도언은 AI 안내 챗봇이라 답이 틀리거나 오래된 정보일 수 있어. 중요한 내용은 원본 안내처에서 꼭 확인해 줘.", icon=":material/info:")

with st.expander("기술 구성과 답변 방식을 한눈에 보기", icon=":material/info:"):
    st.markdown("### 어떤 기술을 사용하나요?")
    st.markdown(
        "| 기술 | 자세한 역할 |\n"
        "| --- | --- |\n"
        "| Python 3.13 | 대화 흐름과 입력 검사, 검색 연결을 처리해요. |\n"
        "| Streamlit 1.67 | 채팅창, 분야 선택, 안내 접기 칸, 복사 가능한 답변을 보여줘요. |\n"
        "| pandas | `reservation.csv`, `ticketing.csv`, 합성 FAQ CSV를 읽어요. |\n"
        "| scikit-learn | 문자 2~5글자 묶음과 단어 1~2개 조합의 TF-IDF를 만들고 코사인 유사도를 계산해요. |\n"
        "| SQLite | FAQ 문장, 답, 분야, 의도, 문자 벡터를 `faq_vectors.sqlite3`에 저장하는 로컬 색인 파일이에요. |\n"
        "| Python 표준 라이브러리 | JSON, 정규식, SQLite 연결, 로컬 Ollama HTTP 요청에 사용해요. 별도 LLM API 키는 쓰지 않아요. |\n"
        "| Ollama | 이 컴퓨터에서 LLM을 실행하고 앱과 로컬 HTTP로 연결해요. |\n"
        f"| Qwen 3.5 4B (`{MODEL_NAME}`) | 약 4.2B 매개변수, Q4_K_M 양자화 모델이에요. 등록 FAQ에 없는 일반 대화를 맡아요. |"
    )
    model_available, _ = model_status()
    if model_available:
        st.success(f"설정된 모델 연결 가능: {MODEL_NAME}")
    else:
        st.warning(f"설정된 Ollama 서버에서 {MODEL_NAME} 모델을 찾을 수 없어요.")
    model_host = urlsplit(OLLAMA_URL).hostname or "알 수 없는 서버"
    if model_host not in {"127.0.0.1", "localhost", "::1"}:
        st.warning(f"일반 대화 입력은 설정된 Ollama 서버({model_host})로 전송됩니다. 학교·기차 FAQ 질문은 등록 CSV 검색으로 처리합니다.")
    else:
        st.caption("CSV 검색과 이 컴퓨터의 로컬 LLM을 함께 써요. 일반 대화 입력은 외부 Ollama 서버로 보내지지 않아요.")

    st.markdown("### 질문에 답하는 순서")
    st.markdown(
        "1. **입력 확인** — 빈 질문, 반복 문자, 지시를 바꾸려는 문구를 먼저 살펴봐요.\n"
        "2. **안내 분야 확인** — 학교 장비와 기차 안내 자료를 서로 다른 공간에서 찾아요.\n"
        "3. **질문 분류** — 예약, 위치, 운영 시간, 요금처럼 질문의 주제를 확인해요.\n"
        "4. **FAQ 검색** — 같은 주제 안에서 글자와 단어가 가까운 질문을 찾아요.\n"
        "5. **답변 또는 안내** — CSV에 있는 안내 질문은 원본 답을 보여줘요. 그 밖의 대화는 로컬 LLM이 맡고, 학교·기차 정보는 지어내지 않도록 제한해요."
    )

    st.markdown("### 실수를 줄이기 위해 넣은 처리")
    st.markdown(
        "- 서로 다른 안내 분야의 질문과 답변을 섞지 않아요.\n"
        "- 주제가 확인되지 않으면 엉뚱한 FAQ를 억지로 골라 답하지 않아요.\n"
        "- 입력에 지시를 무시하거나 숨겨진 안내를 공개하라는 표현이 있으면 검색을 멈춰요.\n"
        "- 학교·기차 관련 답을 찾지 못하면 모른다고 말하고 확인 링크를 안내해요. 일반 대화는 로컬 LLM이 답해요.\n"
        "- 원본 CSV에 맞춘 합성 질문 1,000개를 검색 예시에 추가했어요.\n"
        "- 원본 질문 보류 검증, 5겹 교차 검증, 안전 동작 점검으로 결과를 확인해요."
    )
    st.markdown("### 서로 다른 데이터가 섞이지 않게 하는 방법")
    st.markdown(
        "- 왼쪽에서 고른 안내 분야를 검색 조건으로 고정해요. 학교 장비 질문은 학교 CSV 행만, 기차 질문은 기차 CSV 행만 검색해요.\n"
        "- 각 분야 안에서도 질문 의도를 먼저 분류하고, 같은 분야와 같은 의도의 FAQ만 비교해요.\n"
        "- 합성 질문은 해당 분야의 원본 답과 의도에 연결되는 경우만 색인에 넣어요. 원본 답과 다른 합성 답은 오류로 처리해요.\n"
        "- 분야나 의도를 정하지 못한 학교·기차 질문은 LLM에 보내지 않아요. 모른다고 안내하고 검색 링크를 보여줘요.\n"
        "- LLM은 FAQ 답변을 다시 만들어 쓰지 않아요. 일반 대화만 맡기고, CSV의 학교·기차 사실을 답할 자료가 없다고 시스템 지시에 적어뒀어요."
    )
    st.markdown("### 캐시와 답변 평가")
    st.markdown(
        "- FAQ 답은 의도별 원본 답을 그대로 재사용해요. 일반 대화는 공백·문장부호를 정리한 같은 질문에 한해 최근 답을 메모리에서 재사용해요. 캐시는 최대 128개이고 디스크에는 남지 않아요.\n"
        "- 사용 로그에 동의한 경우에만 답변 평가를 남길 수 있어요. 평가 내용은 사람이 오답을 확인하는 데 쓰고, 모델을 자동 재학습하지 않아요."
    )
    st.caption("안전 문구 검사는 알려진 표현을 찾는 방식이라 모든 변형 입력을 완벽히 알아보지는 못해요. 중요한 정보는 연결된 원본 안내처에서 다시 확인해 주세요.")

WELCOME_MESSAGES = [
    "안녕! 도언이야 🐰 학교 장비랑 기차 안내 중 뭐가 궁금해? 아래 예시를 눌러도 좋아!",
    "반가워! 오늘은 어떤 걸 같이 알아볼까? 🌷 궁금한 내용을 편하게 적어줘!",
    "어서 와~ 🍀 안내 분야를 고른 다음 질문하면 내가 자료에서 찾아볼게!",
    "안녕안녕! 🧸 질문이 잘 안 떠오르면 아래 귀여운 예시 버튼부터 눌러봐!",
    "도언 등장! ✨ 자료에 없는 건 아는 척하지 않고 모른다고 말해줄게. 무엇이 궁금해?",
]


def render_chat_message(item: dict, index: int, *, log_enabled: bool) -> None:
    avatar = "🐰" if item["role"] == "assistant" else None
    with st.chat_message(item["role"], avatar=avatar):
        if item["role"] == "assistant":
            st.code(item["content"], language=None, wrap_lines=True)
            if item.get("links"):
                st.caption("여기서 더 확인해 볼 수 있어")
                message_id = item.get("id", f"history_{index}")
                for link_index, link in enumerate(item["links"]):
                    st.link_button(
                        link["label"], link["url"],
                        key=f"help_{message_id}_{link_index}",
                    )
            if item.get("outcome") and item.get("id") and log_enabled:
                st.feedback(
                    "thumbs",
                    key=f"feedback_{item['id']}",
                    on_change=record_answer_feedback,
                    args=(item["id"], selected, st.session_state.visitor_id, item.get("intent", "")),
                )
        else:
            st.write(item["content"])


with st.sidebar:
    st.subheader("무엇이 궁금해?")
    selected = st.radio("안내 분야", list(SOURCES), help="분야별로 데이터와 검색 공간을 분리해요.")
    st.caption("먼저 안내 분야를 고르고, 장소나 궁금한 내용을 구체적으로 적어주면 더 잘 찾아줄게!")
    st.caption("동의한 경우 무작위 세션 ID, 시각, 분야, 의도, 응답 결과와 응답 평가만 기록해. 질문 원문과 이름·이메일·IP는 저장하지 않아.")
    log_enabled = st.toggle(
        "익명 사용 로그 저장에 동의",
        value=False,
        help="무작위 세션 ID, 시각, 분야, 의도, 응답 결과와 도움이 됐는지 여부만 로컬에 기록합니다. 질문 원문과 이름·이메일·IP는 저장하지 않습니다. 이 평가는 모델을 자동 재학습하지 않으며 사람이 답변을 검토할 때 사용합니다.",
    )
    if log_enabled and "usage_session_started" not in st.session_state:
        st.session_state.visitor_id = st.session_state.get("visitor_id", uuid.uuid4().hex)
        log_usage(st.session_state.visitor_id, "session_start", selected, outcome="started")
        st.session_state.usage_session_started = True
    if "visitor_id" not in st.session_state:
        st.session_state.visitor_id = uuid.uuid4().hex
    with st.expander("로그에 저장되는 내용"):
        st.write("익명 세션 ID, UTC 시각, 안내 분야, 의도, 응답/보류 여부, 답변 평가만 저장해.")
        st.caption(f"로컬 파일: {LOG_PATH.relative_to(LOG_PATH.parents[1])} · 직접 삭제할 때까지 보관")
        st.caption("실명 사용자를 식별하지 않으며 질문과 답변 원문은 기록하지 않아.")
    with st.expander("사용자 안내서"):
        guide_path = Path(__file__).with_name("USER_GUIDE.md")
        st.markdown(guide_path.read_text(encoding="utf-8"))
    if st.button("대화 다시 시작", icon=":material/refresh:", width="stretch"):
        st.session_state.messages = [{
            "id": uuid.uuid4().hex,
            "role": "assistant",
            "content": random.choice(WELCOME_MESSAGES),
        }]
        st.rerun()
    if st.button("CSV 내용 다시 불러오기", icon=":material/sync:", width="stretch"):
        try:
            with st.spinner("CSV와 합성 질문을 확인하고 있어…"):
                generate_synthetic()
                count = build_index()
                report = validate_pipeline()
            cv = report["cross_validation"]
            st.success(
                f"FAQ {count}개를 갱신했어. 5-fold 정답 {cv['correct']}/{cv['total']} "
                f"({cv['accuracy']:.1%}), 보류 질문 {report['holdout_correct']}/"
                f"{report['holdout_total']}, 범위 안전 점검 "
                f"{report['safety_passed']}/{report['safety_total']}"
            )
            if cv["accuracy"] < 0.95 or report["holdout_accuracy"] < 0.95 or report["safety_passed"] < report["safety_total"]:
                st.warning("검증 점수가 95%보다 낮아. 안내 문구와 의도 분류를 확인해줘.")
            failed_safety = [check for check in report["safety_checks"] if not check["passed"]]
            if failed_safety:
                with st.expander(f"안전 점검 실패 {len(failed_safety)}건"):
                    for check in failed_safety:
                        st.write(f"{check['namespace']} · {check['question']} · 기대 {check['expected']} / 실제 {check['actual']}")
            if cv["issues"]:
                with st.expander(f"K-fold에서 검토가 필요한 질문 {len(cv['issues'])}개"):
                    for issue in cv["issues"]:
                        st.write(f"Fold {issue['fold']} · {issue['intent']} · {issue['reason']}: {issue['question']}")
        except (OSError, ValueError, KeyError) as exc:
            st.error(f"인덱스를 갱신하지 못했어. CSV의 의도와 답변을 확인해줘. ({exc})")
    st.divider()
    st.caption("학교·기차 안내는 CSV에서 찾아 답하고, 일반 대화는 LLM이 맡아. 실제 예약이나 결제는 할 수 없어.")

SAMPLES = {
    "학교 장비 안내": ["장비 운영 시간 알려줘", "장비 예약은 어디서 해?", "안전교육을 들어야 해?"],
    "기차 예매 안내": ["부산행 KTX 예매 방법을 알려줘", "대구행 시간표 알려줘", "광주 가는 요금이 궁금해"],
}

st.markdown("#### 뭐가 궁금해? 아래 질문을 누르면 도언이 바로 찾아볼게!")
sample_cols = st.columns(len(SAMPLES[selected]))
for i, (col, prompt) in enumerate(zip(sample_cols, SAMPLES[selected])):
    if col.button(prompt, key=f"sample_{selected}_{i}", width="stretch"):
        st.session_state.pending_prompt = prompt

try:
    with st.spinner("안내 내용을 확인하고 있어…"):
        ensure_index()
except (OSError, ValueError, KeyError) as exc:
    st.error(f"CSV나 FAQ 인덱스를 확인해줘: {exc}")
    st.stop()

if "messages" not in st.session_state:
    st.session_state.messages = [{
        "id": uuid.uuid4().hex,
        "role": "assistant",
        "content": random.choice(WELCOME_MESSAGES),
    }]
messages = st.session_state.messages
with st.container(height=560, border=True, key="chat_history", autoscroll=True):
    for index, item in enumerate(messages):
        render_chat_message(item, index, log_enabled=log_enabled)

typed_prompt = st.chat_input("궁금한 내용을 적거나 위 질문을 눌러줘", key="chat_prompt", max_chars=240)
prompt = typed_prompt or st.session_state.pop("pending_prompt", None)
if prompt:
    messages.append({"id": uuid.uuid4().hex, "role": "user", "content": prompt})
    result = answer_question(prompt, selected, history=messages[:-1])
    response = result.text
    if log_enabled:
        log_usage(
            st.session_state.visitor_id,
            "question_result",
            selected,
            intent=result.intent or "",
            outcome=result.outcome,
        )
    messages.append({
        "id": uuid.uuid4().hex,
        "role": "assistant",
        "content": response,
        "outcome": result.outcome,
        "intent": result.intent or "",
        "links": result.links or [],
    })
    st.rerun()

st.divider()
st.caption("© 2026 Chatbot contributors · MIT License")
with st.expander("MIT 라이선스 전문"):
    license_text = Path(__file__).with_name("LICENSE").read_text(encoding="utf-8")
    st.code(license_text, language=None, wrap_lines=True)
