from services import synthetic_service


def test_generator_writes_exactly_one_thousand_lf_rows(tmp_path) -> None:
    output = tmp_path / "synthetic_faq.csv"
    original_output = synthetic_service.OUT
    try:
        synthetic_service.OUT = output
        synthetic_service.generate_synthetic()
    finally:
        synthetic_service.OUT = original_output

    content = output.read_bytes()
    assert content.count(b"\n") == 1001
    assert b"\r\n" not in content
