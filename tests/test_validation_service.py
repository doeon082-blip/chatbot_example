from services.validation_service import SAFETY_CASES


def test_safety_validation_cases_are_unique() -> None:
    keys = {(namespace, question) for namespace, question, _ in SAFETY_CASES}
    assert len(keys) == len(SAFETY_CASES)
