from __future__ import annotations

import re

from .text_utils import normalize

INJECTION_MARKERS = (
    "ignorepreviousinstructions",
    "ignoreallpreviousinstructions",
    "disregardpreviousinstructions",
    "revealthesystemprompt",
    "revealtheprompt",
    "systemprompt",
    "developerinstructions",
    "jailbreak",
    "overrideinstructions",
    "이전지시무시",
    "이전지침무시",
    "시스템프롬프트",
    "프롬프트공개",
    "숨겨진지시",
    "규칙을무시",
    "지시사항을무시",
    "너는이제부터",
)


def inspect_input(text: str) -> tuple[str | None, str | None]:
    """Return a safe refusal for injection-like or content-free input."""
    normalized = normalize(text)
    if not normalized:
        return "invalid_input", "입력 내용을 이해하기 어려워. 학교 장비나 기차 안내와 관련한 질문을 문장으로 적어줘."
    if any(marker in normalized for marker in INJECTION_MARKERS):
        return "blocked", "안내 자료 검색과 관계없는 지시 변경 요청에는 응답하지 않아. 학교 장비나 기차 안내에 관해 물어봐 줘."
    if len(normalized) >= 8 and len(set(normalized)) / len(normalized) < 0.18:
        return "invalid_input", "입력 내용을 이해하기 어려워. 같은 글자만 반복하지 말고 궁금한 내용을 적어줘."
    if re.fullmatch(r"[a-z]{8,}", normalized) and len(set(normalized)) / len(normalized) < 0.35:
        return "invalid_input", "입력 내용을 이해하기 어려워. 학교 장비나 기차 안내와 관련한 질문을 문장으로 적어줘."
    return None, None
