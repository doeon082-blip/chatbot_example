from services.data_service import write_index
from services.retrieval_service import MIN_MATCH_SCORE, search

SCHOOL = "학교 장비 안내"
TRAIN = "기차 예매 안내"


def test_search_only_returns_the_selected_namespace(tmp_path) -> None:
    database = tmp_path / "index.sqlite3"
    records = [
        (SCHOOL, "location", "장비 위치 어디야", "학교 장비 위치", "reservation.csv"),
        (TRAIN, "location", "기차역 위치 어디야", "기차역 위치", "ticketing.csv"),
    ]
    write_index(records, database)

    school_answer, _, _ = search(
        "장비 위치 어디야", SCHOOL, db_path=database, intent="location", ensure_fresh=False
    )
    train_answer, _, _ = search(
        "기차역 위치 어디야", TRAIN, db_path=database, intent="location", ensure_fresh=False
    )
    assert school_answer == "학교 장비 위치"
    assert train_answer == "기차역 위치"


def test_search_withholds_answers_below_the_match_threshold(tmp_path) -> None:
    database = tmp_path / "index.sqlite3"
    write_index(
        [(SCHOOL, "location", "장비 위치 어디야", "학교 장비 위치", "reservation.csv")],
        database,
    )

    answer, score, matched_question = search(
        "딸기 케이크 레시피", SCHOOL, db_path=database, intent="location", ensure_fresh=False
    )

    assert answer is None
    assert score < MIN_MATCH_SCORE
    assert matched_question is None
