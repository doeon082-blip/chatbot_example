from unittest.mock import patch

import pytest

from services import intent_service
from services.domain_registry import DomainConfig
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


def test_new_keyword_domain_uses_its_registered_rules() -> None:
    namespace = "도서관 안내"
    profile = DomainConfig(
        source_file="library.csv",
        description="도서관 운영 안내를 찾아볼게요.",
        topic_markers=("도서관", "도서 대출"),
        suggested_questions=("도서관 운영 시간 알려줘",),
        routing="keywords",
        intent_cues={"hours": ("운영 시간", "몇 시까지")},
    )
    with patch.dict(intent_service.DOMAIN_CONFIGS, {namespace: profile}):
        intent, clarification = classify_intent("도서관 운영 시간 알려줘", namespace)
        other_intent, other_clarification = classify_intent(
            "도서관 운영 시간 알려줘", "학교 장비 안내"
        )

    assert (intent, clarification) == ("hours", None)
    assert other_intent is None
    assert namespace in other_clarification


def test_negated_faq_keyword_is_clarified_instead_of_returning_a_false_match() -> None:
    intent, clarification = classify_intent(
        "장비 이용료 말고 오늘 서울 날씨 알려줘", "학교 장비 안내"
    )

    assert intent is None
    assert clarification
