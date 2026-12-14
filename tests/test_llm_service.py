import json
from io import BytesIO
from unittest.mock import patch

from services import llm_service


def test_general_reply_cache_reuses_normalized_prompts() -> None:
    llm_service._reply_cache.clear()
    payload = json.dumps({"message": {"content": "짧은 답변"}}).encode()
    fake_response = BytesIO(payload)
    with patch.object(llm_service, "urlopen", return_value=fake_response) as request:
        first = llm_service.generate_general_reply("오늘 기분 어때?")
        second = llm_service.generate_general_reply("오늘 기분 어때")
    assert first == second == "짧은 답변"
    request.assert_called_once()


def test_insecure_remote_ollama_url_is_not_called() -> None:
    with patch.object(llm_service, "OLLAMA_URL", "http://public.example"):
        with patch.object(llm_service, "urlopen", side_effect=AssertionError):
            assert llm_service.generate_general_reply("hello") is None
            assert llm_service.model_status() == (False, llm_service.MODEL_NAME)
