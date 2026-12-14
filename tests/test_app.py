from unittest.mock import patch
from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_streamlit_app_renders_without_exceptions() -> None:
    with patch("services.llm_service.start_model_warmup"):
        app = AppTest.from_file(Path(__file__).parents[1] / "app.py").run(timeout=30)
        app.chat_input[0].set_value("안녕").run(timeout=30)
    conversations = app.session_state["conversations"]
    assert not app.exception
    assert "도언의 작은 안내소" in app.title[0].value
    assert any("나는 도언이야" in message.value for message in app.code)
    assert len(conversations["학교 장비 안내"]) == 3
    assert len(conversations["기차 예매 안내"]) == 1

    app.radio[0].set_value("기차 예매 안내").run(timeout=30)
    assert len(app.session_state["conversations"]["기차 예매 안내"]) == 1
