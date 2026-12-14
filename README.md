# 도언의 작은 안내소

학교 장비 FAQ와 기차 안내 FAQ를 분리해 검색하는 Streamlit 챗봇입니다. FAQ 답변은 CSV 원문에서 가져오고, 등록된 FAQ에 없는 일반 대화는 설정된 Ollama의 Qwen 3.5 4B 모델이 담당합니다.

## 주요 기능

- `reservation.csv`와 `ticketing.csv`를 별도 안내 분야로 검색합니다.
- FAQ 질문은 의도 분류 후 같은 분야·같은 의도 안에서만 찾습니다.
- FAQ 자료와 합성 질문은 의도별 답변 일관성을 확인한 뒤 SQLite 색인에 저장합니다.
- FAQ에 답이 없으면 추측하지 않고 검색·공식 안내 링크를 안내합니다.
- 예약 방법은 설명하지만 실제 신청, 좌석 선택, 결제, 발권은 수행하지 않습니다.
- 일반 대화는 Ollama의 `qwen3.5:4b` 로컬 모델로 처리합니다. 모델 파일은 저장소에 포함하지 않습니다.
- 알려진 프롬프트 인젝션 표현과 비어 있거나 반복된 입력을 차단합니다.
- 로그 저장은 기본으로 꺼져 있습니다. 동의하면 익명 세션·의도·결과와 선택적 답변 평가만 기록하며 질문 원문은 저장하지 않습니다.
- 반복되거나 문장부호만 다른 일반 질문은 프로세스 메모리의 제한된 캐시에서 답을 재사용합니다. 캐시는 디스크에 기록되지 않습니다.

## 기술 구성

| 영역 | 구성 | 설명 |
| --- | --- | --- |
| 화면 | Streamlit 1.67.0 | 채팅, 분야 선택, 안내, 답변 평가 UI |
| 처리 | Python 3.13 | 입력 안전 검사, 의도 라우팅, 답변 흐름 |
| 데이터 읽기 | pandas | UTF-8 CSV를 읽고 필수 열과 원본 행을 검증 |
| FAQ 검색 | scikit-learn | 문자 2~5그램과 단어 1~2그램 TF-IDF, 코사인 유사도 및 단어 포함률을 함께 사용 |
| 색인 | SQLite | FAQ의 분야, 의도, 질문, 정답과 문자 벡터를 로컬 `faq_vectors.sqlite3`에 저장 |
| 대화 모델 | Ollama + Qwen 3.5 4B | 기본은 로컬 추론. 앱은 설정된 Ollama HTTP API를 Python 표준 라이브러리로 호출 |
| 검증 | pytest, StratifiedKFold | 서비스 단위 테스트, 원본 보류 데이터 평가, 5겹 교차검증, 안전 동작 확인 |

화면은 Streamlit의 기본 채팅, 컨테이너, 컬럼, 버튼, 안내 상자와 테마 설정으로 구성하며, 커스텀 HTML/CSS는 사용하지 않습니다.

내부 계산에 쓰는 유사도 점수와 매칭 예시는 사용자 화면에 표시하지 않습니다. 이 프로젝트의 검색 색인은 일반적인 외부 벡터 데이터베이스가 아니라 SQLite에 저장한 특성 벡터와 scikit-learn 계산으로 구성합니다.

## 데이터 분리

1. 사이드바에서 고른 분야를 SQLite 조회의 `namespace` 조건으로 적용합니다.
2. 질문을 의도별로 분류하고 같은 분야의 같은 의도에 속한 FAQ만 비교합니다.
3. 합성 질문은 원본 `train` 의도와 정답에 맞춰 만들고, `test` 질문과 같거나 지나치게 비슷한 표현은 생성에서 제외합니다. 합성 행의 정답도 해당 분야 원본과 일치해야 하며, 다른 정답을 가진 같은 의도는 색인 생성 중 오류로 거절합니다.
4. 분류되지 않은 학교·기차 질문은 LLM에 보내지 않습니다. 이 경로는 보류 답변과 확인 링크를 돌려줍니다.
5. LLM은 FAQ 답변을 고쳐 쓰거나 학교·기차 정보를 생성하지 않고 일반 대화만 합니다.

## 안내 분야 늘리기

새 CSV 분야를 추가할 때는 다음 순서로 작업합니다.

1. 새 CSV를 `split,intent,question,answer` 열로 만들고, 각 의도에는 하나의 정답만 둡니다. 각 의도에 원본 `train` 질문을 5개 이상 넣어 5겹 검증이 가능하게 합니다.
2. `services/domain_registry.py`의 `DOMAIN_CONFIGS`에 CSV 파일명, 설명, 분야 표식, 예시 질문과 분류 규칙을 등록합니다. 일반 분야는 `routing="keywords"`와 `intent_cues`를 쓰고, 장소와 행동을 각각 찾아야 하는 분야는 `routing="entity_action"`과 `entity_aliases`, `action_cues`를 설정합니다.
3. 공식 안내 링크가 있으면 출처를 확인한 URL을 해당 분야 설정에 넣습니다. 예약을 실제로 대신 처리하지 않는 분야라면 예약 의도와 안내 문구도 설정합니다.
4. 해당 분야의 라우팅과 데이터 격리 회귀 테스트를 추가한 뒤 `python train.py`로 합성 질문, 보류 데이터, 5겹 검증과 안전 점검을 확인합니다.

합성 질문은 새 분야의 원본 질문을 문장 변형의 씨앗으로 사용합니다. CSV, 분야 설정, 안내 링크가 준비되지 않은 새 분야는 앱에서 자동 활성화되지 않습니다. 검증률은 현재 자료에 대한 결과이며 실제 사용 정확도를 보장하지 않습니다.

## 로컬 실행

Python 3.13과 Ollama가 필요합니다.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
ollama pull qwen3.5:4b
streamlit run app.py
```

`OLLAMA_URL`과 `CHATBOT_LLM_MODEL` 환경 변수를 바꾸면 다른 Ollama 서버나 모델을 지정할 수 있습니다. 기본 주소는 `http://127.0.0.1:11434`입니다.

## 테스트와 FAQ 검증

```powershell
pytest -q
python train.py
```

`train.py`는 1,000개의 합성 FAQ 질문을 생성하고 SQLite 색인을 다시 만든 뒤 원본 보류 질문, 5겹 교차검증과 안전 동작을 확인합니다. 교차검증 점수는 현재 데이터셋에서의 결과이며, 실제 사용자 정확도를 보장하지 않습니다. 합성 데이터는 교차검증 평가 쪽에 섞지 않습니다.

5겹 검증은 질문 분류와 최소 검색 점수를 개발 중 조정하는 데 사용합니다. 별도 `test` 행은 색인에 넣지 않고 최종 점검에만 사용합니다. 자료가 작으므로 검증률을 배포 환경의 보장 정확도로 해석하지 말고, 실제 사용 전 새 질문을 더 모아 다시 평가해야 합니다.

## Streamlit Community Cloud 배포

1. GitHub 저장소를 Streamlit Community Cloud에 연결하고 `app.py`를 엔트리 파일로 선택합니다.
2. `requirements.txt`가 배포 시 의존성을 설치합니다.
3. Streamlit Cloud에는 이 컴퓨터의 Ollama가 없으므로 일반 대화 모델을 쓰려면 별도의 원격 Ollama 서버가 필요합니다. Cloud 앱의 Secrets에 `OLLAMA_URL`, `CHATBOT_LLM_MODEL`, 그리고 필요한 경우 `OLLAMA_API_KEY`를 설정합니다.
4. 원격 모델 주소는 HTTPS와 인증이 적용된 서버를 사용합니다. 인증 없이 공개한 Ollama 포트를 인터넷에 노출하지 마세요.
5. 원격 모델 주소를 설정하지 않으면 CSV FAQ 검색은 동작하지만 일반 대화는 사용할 수 없습니다.

아래 설정 파일은 예시일 뿐이며 커밋하지 않습니다.

```toml
OLLAMA_URL = "https://your-authenticated-ollama.example"
CHATBOT_LLM_MODEL = "qwen3.5:4b"
OLLAMA_API_KEY = "set-in-streamlit-cloud-secrets"
```

## 로그와 피드백

응답 평가 수집은 사용자가 로그에 동의했을 때만 표시됩니다. 평가는 오답 검토용 신호이며 자동 강화학습이나 자동 배포를 수행하지 않습니다. 검토된 수정은 CSV와 테스트에 먼저 반영한 뒤 배포해야 합니다.

## 라이선스

MIT. 자세한 조건은 [`LICENSE`](LICENSE)를 확인하세요.

Qwen 3.5 4B 모델 파일은 이 저장소에 포함하지 않습니다. 해당 모델은 Apache 2.0 라이선스이며 별도 조건은 [모델 카드](https://huggingface.co/Qwen/Qwen3.5-4B)를 확인하세요.
