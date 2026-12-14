"""Build or refresh the local FAQ vector index (no model training required)."""
import argparse
from pathlib import Path

from services.config import DB_PATH
from services.data_service import build_index
from services.synthetic_service import generate_synthetic
from services.validation_service import validate_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="CSV FAQ 벡터 검색 인덱스 생성")
    parser.add_argument("--output", default=str(DB_PATH), help="SQLite 인덱스 파일 경로")
    parser.add_argument("--folds", type=int, default=5, help="원본 학습 데이터 층화 K-fold 수")
    args = parser.parse_args()
    if args.folds < 2:
        parser.error("--folds는 2 이상이어야 합니다.")
    generate_synthetic()
    count = build_index(Path(args.output))
    print(f"검색 인덱스 준비 완료: {count}개 FAQ → {args.output}")
    report = validate_pipeline(args.folds, Path(args.output))
    if report["holdout_total"]:
        print(
            f"원본 CSV 보류 질문 정확 일치율: {report['holdout_correct']}/"
            f"{report['holdout_total']} ({report['holdout_accuracy']:.1%})"
        )
    cv = report["cross_validation"]
    for result in cv["folds"]:
        print(
            f"Fold {result['fold']}: 정답 {result['correct']}/{result['total']} "
            f"({result['accuracy']:.1%}), 응답 커버리지 {result['coverage']:.1%}"
        )
    print(
        f"{args.folds}-fold 전체: 정답 {cv['correct']}/{cv['total']} "
        f"({cv['accuracy']:.1%}), 응답 커버리지 {cv['coverage']:.1%}, "
        f"응답 중 정답률 {cv['answered_accuracy']:.1%}"
    )
    print(f"범위·모호성 안전 점검: {report['safety_passed']}/{report['safety_total']}")
    for check in report["safety_checks"]:
        if not check["passed"]:
            print(
                f"안전 점검 실패 ({check['namespace']}, expected={check['expected']}, "
                f"actual={check['actual']}): {check['question']}"
            )
    for issue in cv["issues"]:
        print(
            f"검토 필요 (fold {issue['fold']}, {issue['intent']}, {issue['reason']}): "
            f"{issue['question']}"
        )


if __name__ == "__main__":
    main()
