from urllib.parse import urlencode

from .text_utils import normalize

KORAIL_TICKETS_URL = "https://www.korail.com/ticket/reserve"


def build_help_links(question: str, namespace: str, intent: str | None = None) -> list[dict[str, str]]:
    """Return safe search destinations; never invent an institution portal URL."""
    text = normalize(question)
    is_train_question = namespace == "기차 예매 안내" or any(
        marker in text for marker in ("ktx", "기차", "열차", "승차권", "부산", "대구", "광주")
    )
    if is_train_question:
        links = [{"label": "코레일 승차권·열차 정보 확인", "url": KORAIL_TICKETS_URL}]
    else:
        links = []
    params = urlencode({"query": question.strip()})
    links.append({"label": "네이버에서 관련 내용 검색", "url": f"https://search.naver.com/search.naver?{params}"})
    return links
