# 기여 안내

## 데이터 수정

- 분야별 원본 CSV는 `split`, `intent`, `question`, `answer` 열을 사용합니다.
- 같은 분야의 한 `intent`는 하나의 정답 문구만 가져야 합니다.
- 원본 CSV의 검증용 `test` 행을 합성 데이터나 색인에 섞지 않습니다.
- 합성 질문은 원본 `train` 의도와 답에 맞춰 만들고 원본 답은 바꾸지 않습니다. `test` 질문과 같거나 매우 비슷한 변형은 제외합니다.
- 개인정보, 토큰, 개인 경로, 로컬 로그와 생성된 SQLite 파일은 커밋하지 않습니다.

## 코드 변경 확인

```powershell
python -m pip install -r requirements-dev.txt
ruff check .
vulture services ui app.py train.py generate_synthetic.py model.py --min-confidence 80
python -m pytest -q
python train.py
```

검색 범위, 프롬프트 안전 검사, 예약 안내 문구를 바꿀 때는 관련 회귀 테스트를 함께 수정합니다. 사용자 평가만으로 모델을 자동 업데이트하지 않습니다. 답변 변경은 사람이 검토하고 원본 데이터와 holdout/K-fold 검증을 다시 거칩니다.
