import sqlite3

from services.usage_log_service import log_usage


def test_usage_log_stores_metadata_without_prompt_or_similarity(tmp_path) -> None:
    database = tmp_path / "usage.sqlite3"
    log_usage("random-session", "answer_feedback", "학교 장비 안내", "location", "helpful", database)
    with sqlite3.connect(database) as connection:
        columns = {row[1] for row in connection.execute("PRAGMA table_info(usage_events)")}
        event = connection.execute("SELECT event,outcome FROM usage_events").fetchone()
    assert event == ("answer_feedback", "helpful")
    assert "similarity" not in columns
    assert "question" not in columns


def test_usage_log_storage_failure_does_not_raise(tmp_path) -> None:
    parent_is_file = tmp_path / "not-a-directory"
    parent_is_file.write_text("block directory creation", encoding="utf-8")
    assert log_usage(
        "random-session",
        "question_result",
        log_path=parent_is_file / "usage.sqlite3",
    ) is False
