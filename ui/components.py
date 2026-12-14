from __future__ import annotations

from collections.abc import Callable

import streamlit as st

from services.config import SOURCES

SAMPLES = {
    "학교 장비 안내": [
        "장비 운영 시간 알려줘",
        "장비 예약은 어디서 해?",
        "안전교육을 들어야 해?",
    ],
    "기차 예매 안내": [
        "부산행 KTX 예매 방법을 알려줘",
        "대구행 시간표 알려줘",
        "광주 가는 요금이 궁금해",
    ],
}

WELCOME_MESSAGES = [
    "안녕! 도언이야 🐰 학교 장비랑 기차 안내 중 뭐가 궁금해? 아래 예시를 눌러도 좋아!",
    "반가워! 오늘은 어떤 걸 같이 알아볼까? 🌷 궁금한 내용을 편하게 적어줘!",
    "어서 와~ 🍀 안내 분야를 고른 다음 질문하면 내가 자료에서 찾아볼게!",
    "안녕안녕! 🧸 질문이 잘 안 떠오르면 아래 귀여운 예시 버튼부터 눌러봐!",
    "도언 등장! ✨ 자료에 없는 건 아는 척하지 않고 모른다고 말해줄게. 무엇이 궁금해?",
]


def render_header(*, model_name: str, model_available: bool, model_host: str) -> None:
    with st.container(border=True):
        title, mascot = st.columns([5, 1], vertical_alignment="center")
        with title:
            st.title("도언의 작은 안내소", anchor=False)
            st.caption("안녕! 궁금한 걸 편하게 물어봐. 학교 장비와 기차 안내를 같이 찾아볼게.")
        with mascot:
            st.markdown("## 🐰🌷")

        status, scope = st.columns(2)
        with status:
            if model_available:
                st.success(f"일반 대화 모델 사용 가능 · {model_name}", icon=":material/smart_toy:")
            else:
                st.warning("일반 대화 모델에 연결되지 않았어요. FAQ 안내는 계속 사용할 수 있어요.", icon=":material/cloud_off:")
        with scope:
            if model_host in {"127.0.0.1", "localhost", "::1"}:
                st.info("학교·기차 안내는 CSV에서 찾고, 일반 대화는 이 컴퓨터의 모델이 답해요.", icon=":material/verified_user:")
            else:
                st.info(f"일반 대화 입력은 설정된 모델 서버({model_host})로 전송돼요.", icon=":material/info:")

    st.warning(
        "안내가 틀리거나 오래됐을 수 있어요. 예약 방법은 알려주지만 실제 예약이나 결제는 대신하지 않아요. 중요한 내용은 공식 안내처에서 확인해 주세요.",
        icon=":material/lightbulb:",
    )


def render_technology_panel(
    *,
    model_name: str,
    model_available: bool,
    model_host: str,
    is_local_model: bool,
) -> None:
    with st.expander("기술 구성과 답변 방식을 한눈에 보기", icon=":material/menu_book:"):
        st.markdown("#### 🧁 사용 기술")
        st.markdown(
            "| 기술 | 하는 일 |\n"
            "| --- | --- |\n"
            "| Python 3.13 | 입력 검사, 질문 분류, 답변 처리를 연결해요. |\n"
            "| Streamlit 1.67 | 채팅, 예시 질문, 안내 카드와 복사 가능한 답변을 그려요. |\n"
            "| pandas | 원본 CSV와 합성 질문 CSV를 읽고 열을 검사해요. |\n"
            "| scikit-learn | 문자·단어 TF-IDF와 코사인 점수로 FAQ 후보를 찾고, 문서 벡터는 재사용해요. |\n"
            "| SQLite | 안내 분야와 의도별 FAQ 색인을 로컬 파일로 관리해요. |\n"
            f"| Ollama + `{model_name}` | {'이 컴퓨터' if is_local_model else '설정된 모델 서버'}에서 일반 대화를 처리해요. |"
        )

        if model_available:
            st.success(f"연결 상태: {model_name} 사용 가능")
        else:
            st.warning(f"연결 상태: {model_name} 모델을 사용할 수 없음. FAQ 검색은 이용 가능")

        if is_local_model:
            st.caption("일반 대화는 로컬 Ollama로 전달돼요. 외부 모델 서버로 보내지 않습니다.")
        else:
            st.caption(f"일반 대화 입력은 {model_host}로 전송돼요. 학교·기차 FAQ 질문은 앱의 CSV 검색이 처리해요.")

        st.markdown("#### 🐾 답변하는 순서")
        st.markdown(
            "1. 빈 입력, 반복 문자, 일부 지시 변경 문구를 검사해요.\n"
            "2. 선택한 안내 분야 안에서 질문 주제를 확인해요.\n"
            "3. 같은 분야와 같은 주제의 FAQ만 검색해요.\n"
            "4. 등록된 안내 질문이면 CSV에 기록된 답을 보여줘요.\n"
            "5. 일반 대화만 LLM에 보내고, 학교·기차 정보는 자료가 없으면 추측하지 않아요."
        )

        with st.expander("다른 데이터가 섞이지 않게 하는 방법"):
            st.markdown(
                "- 선택한 분야를 SQLite 검색 조건으로 고정해요.\n"
                "- 같은 분야에서도 질문 의도가 확인된 FAQ만 비교해요.\n"
                "- 합성 질문은 해당 분야의 원본 의도와 정답에 맞는 행만 색인에 넣어요.\n"
                "- 분류되지 않은 학교·기차 질문은 LLM으로 보내지 않아요.\n"
                "- LLM은 등록 FAQ 답을 다시 쓰지 않도록 분리했어요."
            )

        with st.expander("캐시, 평가와 안전 처리"):
            st.markdown(
                "- 같은 문장으로 다시 물으면 최대 128개까지 메모리 캐시를 활용해요. 캐시는 디스크에 저장하지 않아요.\n"
                "- 답변 평가는 로그 저장에 동의한 경우에만 기록돼요. 사람이 검토하며, 자동 강화학습은 하지 않아요.\n"
                "- 안전 문구 검사는 알려진 패턴을 찾는 방식이라 모든 변형 공격을 막지는 못해요."
            )


def render_suggestions(namespace: str) -> None:
    st.markdown("### 🍓 이렇게 물어볼 수 있어요")
    st.caption("질문 카드를 누르면 채팅창에 바로 물어봐요.")
    cols = st.columns(3)
    for index, (col, prompt) in enumerate(zip(cols, SAMPLES[namespace])):
        with col:
            with st.container(border=True):
                st.markdown(f"**{prompt}**")
                if st.button(
                    "이 질문하기",
                    key=f"sample_{namespace}_{index}",
                    icon=":material/chat_bubble_outline:",
                    width="stretch",
                ):
                    st.session_state.pending_prompt = prompt


def render_chat_message(
    item: dict,
    index: int,
    *,
    namespace: str,
    log_enabled: bool,
    visitor_id: str,
    feedback_callback: Callable[..., None],
) -> None:
    avatar = "🐰" if item["role"] == "assistant" else None
    with st.chat_message(item["role"], avatar=avatar):
        if item["role"] == "assistant":
            st.code(item["content"], language=None, wrap_lines=True)
            if item.get("links"):
                st.caption("🌼 더 확인하고 싶다면")
                message_id = item.get("id", f"history_{index}")
                for link_index, link in enumerate(item["links"]):
                    st.link_button(
                        link["label"],
                        link["url"],
                        key=f"help_{message_id}_{link_index}",
                    )
            if item.get("outcome") and item.get("id") and log_enabled:
                st.feedback(
                    "thumbs",
                    key=f"feedback_{item['id']}",
                    on_change=feedback_callback,
                    args=(item["id"], namespace, visitor_id, item.get("intent", "")),
                )
        else:
            st.write(item["content"])
