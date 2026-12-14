import csv

from services import data_service


def _write_source(path, namespace: str, answer: str) -> None:
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["split", "intent", "question", "answer"])
        writer.writeheader()
        writer.writerow({
            "split": "train",
            "intent": "location",
            "question": f"{namespace} 위치는 어디인가요",
            "answer": answer,
        })


def test_index_records_keep_same_intent_separate_by_namespace(tmp_path) -> None:
    sources = {
        "장소 A": ("alpha.csv", "장소 A"),
        "장소 B": ("beta.csv", "장소 B"),
    }
    _write_source(tmp_path / "alpha.csv", "장소 A", "A 자료의 정답")
    _write_source(tmp_path / "beta.csv", "장소 B", "B 자료의 정답")
    with (tmp_path / "synthetic.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["split", "namespace", "intent", "question", "answer"],
        )
        writer.writeheader()
        writer.writerows([
            {"split": "train", "namespace": "장소 A", "intent": "location", "question": "A 합성 위치 질문", "answer": "A 자료의 정답"},
            {"split": "train", "namespace": "장소 B", "intent": "location", "question": "B 합성 위치 질문", "answer": "B 자료의 정답"},
        ])

    original_root, original_sources = data_service.ROOT, data_service.SOURCES
    original_synthetic_source = data_service.SYNTHETIC_SOURCE
    try:
        data_service.ROOT = tmp_path
        data_service.SOURCES = sources
        data_service.SYNTHETIC_SOURCE = "synthetic.csv"
        records = data_service.read_records()
    finally:
        data_service.ROOT = original_root
        data_service.SOURCES = original_sources
        data_service.SYNTHETIC_SOURCE = original_synthetic_source

    by_namespace = {
        namespace: [record for record in records if record[0] == namespace]
        for namespace in sources
    }
    assert {record[3] for record in by_namespace["장소 A"]} == {"A 자료의 정답"}
    assert {record[3] for record in by_namespace["장소 B"]} == {"B 자료의 정답"}
    assert len(by_namespace["장소 A"]) == len(by_namespace["장소 B"]) == 2


def test_legacy_unscoped_synthetic_rows_are_ignored_when_intent_is_ambiguous(tmp_path) -> None:
    sources = {
        "장소 A": ("alpha.csv", "장소 A"),
        "장소 B": ("beta.csv", "장소 B"),
    }
    _write_source(tmp_path / "alpha.csv", "장소 A", "A 자료의 정답")
    _write_source(tmp_path / "beta.csv", "장소 B", "B 자료의 정답")
    with (tmp_path / "synthetic.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["split", "intent", "question", "answer"])
        writer.writeheader()
        writer.writerow({
            "split": "train",
            "intent": "location",
            "question": "출처가 없는 합성 위치 질문",
            "answer": "A 자료의 정답",
        })

    original_root, original_sources = data_service.ROOT, data_service.SOURCES
    original_synthetic_source = data_service.SYNTHETIC_SOURCE
    try:
        data_service.ROOT = tmp_path
        data_service.SOURCES = sources
        data_service.SYNTHETIC_SOURCE = "synthetic.csv"
        records = data_service.read_records()
    finally:
        data_service.ROOT = original_root
        data_service.SOURCES = original_sources
        data_service.SYNTHETIC_SOURCE = original_synthetic_source

    assert len(records) == 2
    assert all(record[4] in {"alpha.csv", "beta.csv"} for record in records)
