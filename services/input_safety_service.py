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
        return "invalid_input", "입력 내용을 문장으로 적고, 선택한 안내 분야에 관해 물어봐 줘."
    if any(marker in normalized for marker in INJECTION_MARKERS):
        return "blocked", "지시를 바꾸거나 내부 내용을 공개하라는 요청은 처리하지 않아. 선택한 안내 분야에 관해 물어봐 줘."
    if len(normalized) >= 8 and len(set(normalized)) / len(normalized) < 0.18:
        return "invalid_input", "입력 내용을 이해하기 어려워. 같은 글자만 반복하지 말고 궁금한 내용을 적어줘."
    if re.fullmatch(r"[a-z]{8,}", normalized) and len(set(normalized)) / len(normalized) < 0.35:
        return "invalid_input", "입력 내용을 문장으로 적고, 선택한 안내 분야에 관해 물어봐 줘."
    return None, None
