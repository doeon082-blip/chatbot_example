import csv

from services import synthetic_service


def test_generator_writes_one_thousand_lf_rows_with_namespace(tmp_path) -> None:
    output = tmp_path / "synthetic_faq.csv"
    generated = synthetic_service.generate_synthetic(output)

    with output.open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    content = output.read_bytes()
    assert generated == len(rows) == 1000
    assert set(rows[0]) == {"split", "namespace", "intent", "question", "answer"}
    assert {row["namespace"] for row in rows} == set(synthetic_service.SOURCES)
    assert content.count(b"\n") == 1001
    assert b"\r\n" not in content


def test_generator_supports_new_domains_with_overlapping_intent_names(tmp_path) -> None:
    domain_sources = {
        "장소 A": ("alpha.csv", "장소 A"),
        "장소 B": ("beta.csv", "장소 B"),
    }
    for filename, namespace, answer in (
        ("alpha.csv", "장소 A", "A 자료의 정답"),
        ("beta.csv", "장소 B", "B 자료의 정답"),
    ):
        with (tmp_path / filename).open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=["split", "intent", "question", "answer"])
            writer.writeheader()
            for number in range(5):
                writer.writerow({
                    "split": "train",
                    "intent": "location",
                    "question": f"{namespace} 위치를 어떻게 확인하나요 {number}",
                    "answer": answer,
                })

    original_root, original_sources = synthetic_service.ROOT, synthetic_service.SOURCES
    try:
        synthetic_service.ROOT = tmp_path
        synthetic_service.SOURCES = domain_sources
        output = tmp_path / "expanded.csv"
        synthetic_service.generate_synthetic(output, target_count=1000)
    finally:
        synthetic_service.ROOT, synthetic_service.SOURCES = original_root, original_sources

    with output.open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 1000
    assert {row["namespace"] for row in rows} == set(domain_sources)
    assert all(
        row["answer"] == ("A 자료의 정답" if row["namespace"] == "장소 A" else "B 자료의 정답")
        for row in rows
    )
