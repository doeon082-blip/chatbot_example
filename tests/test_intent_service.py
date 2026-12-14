import pytest

from services.intent_service import classify_intent


@pytest.mark.parametrize(
    ("question", "expected_intent"),
    [
        ("어느 건물에 있나요", "location"),
        ("처음 사용해요", "training"),
    ],
)
def test_common_question_phrasings_route_to_their_faq(question: str, expected_intent: str) -> None:
    intent, clarification = classify_intent(question, "학교 장비 안내")
    assert intent == expected_intent
    assert clarification is None
