from services.config import SOURCES
from ui.session import MAX_CHAT_MESSAGES, trim_messages


def test_long_conversation_is_trimmed_and_marked_by_domain() -> None:
    messages = [
        {"id": str(index), "role": "user", "content": f"질문 {index}"}
        for index in range(MAX_CHAT_MESSAGES + 10)
    ]
    namespace = next(iter(SOURCES))

    assert trim_messages(messages, namespace) is True
    assert len(messages) == MAX_CHAT_MESSAGES
    assert messages[0]["context_scope"] == "history_notice"
    assert messages[0]["namespace"] == namespace
    assert messages[-1]["content"] == f"질문 {MAX_CHAT_MESSAGES + 9}"
