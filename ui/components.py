from pathlib import Path

import streamlit as st

from services.domain_registry import DOMAIN_CONFIGS


def render_header(*, model_name: str, model_available: bool, model_host: str) -> None:
    with st.container(border=True):
        title, mascot = st.columns([5, 1], vertical_alignment="center")
        with title:
            st.title("도언의 작은 안내소", anchor=False)
            st.caption("안녕! 궁금한 걸 편하게 물어봐. 선택한 안내 자료에서 찾아볼게.")
        with mascot:
            st.markdown("## 🐰🌷")

        status, scope = st.columns(2)
        with status:
            if model_available:
                st.success(f"일반 대화 모델 사용 가능 · {model_name}", icon=":material/smart_toy:")
            else:
                st.warning(
                    "일반 대화 모델에 연결되지 않았어요. FAQ 안내는 계속 사용할 수 있어요.",
                    icon=":material/cloud_off:",
                )
        with scope:
            if model_host in {"127.0.0.1", "localhost", "::1"}:
                st.info(
                    "선택한 안내 자료는 CSV에서 찾고, 일반 대화는 이 컴퓨터의 모델이 답해요.",
                    icon=":material/verified_user:",
                )
            else:
                st.info(
                    f"일반 대화 입력은 설정된 모델 서버({model_host})로 전송돼요.",
                    icon=":material/info:",
                )

    st.warning(
        "안내가 틀리거나 오래됐을 수 있어요. 예약 방법은 알려주지만 실제 예약이나 결제는 대신하지 않아요. "
        "중요한 내용은 공식 안내처에서 확인해 주세요.",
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
            f"| Ollama + `{model_name}` | "
            f"{'이 컴퓨터' if is_local_model else '설정된 모델 서버'}에서 일반 대화를 처리해요. |"
        )

        if model_available:
            st.success(f"연결 상태: {model_name} 사용 가능")
        else:
            st.warning(f"연결 상태: {model_name} 모델을 사용할 수 없음. FAQ 검색은 이용 가능")

        if is_local_model:
            st.caption("일반 대화는 로컬 Ollama로 전달돼요. 외부 모델 서버로 보내지 않습니다.")
        else:
            st.caption(
                f"일반 대화 입력은 {model_host}로 전송돼요. "
                "등록된 안내 분야 질문은 앱의 해당 CSV에서 찾아요."
            )

        st.markdown("#### 🐾 답변하는 순서")
        st.markdown(
            "1. 빈 입력, 반복 문자, 일부 지시 변경 문구를 검사해요.\n"
            "2. 선택한 안내 분야 안에서 질문 주제를 확인해요.\n"
            "3. 같은 분야와 같은 주제의 FAQ만 검색해요.\n"
            "4. 등록된 안내 질문이면 CSV에 기록된 답을 보여줘요.\n"
            "5. 일반 대화만 LLM에 보내고, 등록된 안내 분야는 자료가 없으면 추측하지 않아요."
        )

        with st.expander("다른 데이터가 섞이지 않게 하는 방법"):
            st.markdown(
                "- 선택한 분야를 SQLite 검색 조건으로 고정해요.\n"
                "- 분야마다 대화 기록과 입력창을 따로 유지해요.\n"
                "- 같은 분야에서도 질문 의도가 확인된 FAQ만 비교해요.\n"
                "- 합성 질문은 원본 학습 의도와 정답에 맞춰 만들고, 검증용 질문과 겹치는 표현은 제외해요.\n"
                "- 합성 질문도 해당 분야의 의도와 정답이 맞는 행만 색인에 넣어요.\n"
                "- 등록된 분야와 관련된 미분류 질문은 LLM으로 보내지 않아요.\n"
                "- LLM에는 같은 분야의 일반 대화 기록만 전달하고 FAQ 답변은 제외해요."
            )

        with st.expander("캐시, 평가와 안전 처리"):
            st.markdown(
                "- 같은 문장으로 다시 물으면 최대 128개까지 메모리 캐시를 활용해요. 캐시는 디스크에 저장하지 않아요.\n"
                "- FAQ 검색 후보의 관련도 점수가 설정 기준보다 낮으면 답변을 보류해요.\n"
                "- 답변 평가는 로그 저장에 동의한 경우에만 기록돼요. 사람이 검토하며, 자동 강화학습은 하지 않아요.\n"
                "- 안전 문구 검사는 알려진 패턴을 찾는 방식이라 모든 변형 공격을 막지는 못해요."
            )


def render_domain_card(namespace: str) -> None:
    profile = DOMAIN_CONFIGS.get(namespace)
    with st.container(border=True):
        st.markdown(f"### 🍡 {namespace}")
        st.caption(profile.description if profile else "선택한 안내 자료를 찾아볼게요.")


def render_footer() -> None:
    left, right = st.columns([3, 1])
    with left:
        st.caption("🐣 안내가 틀릴 수도 있어요. 중요한 내용은 공식 안내처에서 확인해 주세요.")
    with right:
        st.caption("© 2026 · MIT License")
    with st.expander("MIT 라이선스 전문"):
        license_text = Path(__file__).resolve().parents[1].joinpath("LICENSE").read_text(encoding="utf-8")
        st.code(license_text, language=None, wrap_lines=True)
