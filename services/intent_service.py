from .config import SOURCES
from .text_utils import normalize


def classify_intent(query: str, namespace: str) -> tuple[str | None, str | None]:
    """Route only confident known domains/intents and clarify ambiguous requests."""
    if namespace not in SOURCES:
        return None, "안내 분야를 먼저 선택해 줘."
    text = normalize(query)
    if namespace == "학교 장비 안내" and any(k in text for k in ("ktx", "기차", "열차", "승차권", "부산", "대구", "동대구", "광주")):
        return None, "이 질문은 기차 예매 안내에 가까워 보여. 왼쪽에서 ‘기차 예매 안내’를 선택해 줄래?"
    if namespace == "기차 예매 안내" and any(k in text for k in ("실습포털", "장비", "안전교육", "창의관")):
        return None, "이 질문은 학교 장비 안내에 가까워 보여. 왼쪽에서 ‘학교 장비 안내’를 선택해 줄래?"

    if namespace == "학교 장비 안내":
        cues = {
            "cancel": ("취소", "철회"),
            "training": (
                "안전교육", "교육", "안전수칙", "처음사용", "처음쓰", "처음이용", "첫사용",
            ),
            "fee": ("이용료", "요금", "비용", "무료", "유료", "재료", "사용료", "얼마", "돈내야", "돈내"),
            "hours": ("운영시간", "운영", "여는시간", "닫는시간", "이용가능시간", "언제이용", "몇시", "개방시간"),
            "location": (
                "위치", "주소", "장소", "건물", "몇층", "몇호", "어디에", "어디예요",
                "어디있", "어디로가", "찾아가는곳", "찾아가는길",
            ),
            "reserve": ("예약", "신청", "빌리"),
        }
        matches = [intent for intent, words in cues.items() if any(word in text for word in words)]
        if "cancel" in matches:
            matches = ["cancel"]
        elif "reserve" in matches and "location" in matches:
            matches.remove("location")
        if len(matches) > 1:
            return None, "한 번에 한 가지씩 물어봐 주면 더 정확히 찾아줄게! 예약, 위치, 운영 시간, 안전교육, 이용료 중 하나를 골라줘."
        if matches:
            return matches[0], None
        return None, None

    city_aliases = {
        "busan": ("부산역", "부산"),
        "daegu": ("동대구", "대구"),
        "gwangju": ("광주송정", "광주"),
    }
    cities = {city for city, aliases in city_aliases.items() if any(alias in text for alias in aliases)}
    action_cues = {
        "schedule": ("시간표", "운행", "출발시간", "출발시각", "열차시간", "열차편", "시간확인", "막차", "첫차", "몇시", "언제출발", "오전", "오후", "아침", "저녁"),
        "fare": ("요금", "운임", "가격", "비용", "표값", "얼마", "요금표"),
        "book": ("예매", "예약", "구매", "사고싶", "끊고싶", "표끊", "표사는방법", "표사고", "표구입", "표두장", "표한장", "표한"),
    }
    actions = [intent for intent, words in action_cues.items() if any(word in text for word in words)]
    if len(cities) > 1:
        return None, "현재는 한 곳의 목적지 안내만 할 수 있어. 부산·대구·광주 중 한 곳을 골라줘!"
    if len(actions) > 1:
        return None, "예매, 시간표, 요금 중 한 가지를 골라서 물어봐 주면 더 정확히 안내할게!"
    if not cities and actions:
        return None, "어느 목적지인지 부산·대구·광주 중에서 알려줄래?"
    if cities and not actions:
        return None, "예매, 시간표, 요금 중 어떤 안내가 필요해?"
    if not cities and not actions:
        return None, "부산·대구·광주 중 목적지와 예매·시간표·요금 중 궁금한 내용을 함께 알려줘!"
    return f"{actions[0]}_{next(iter(cities))}", None
