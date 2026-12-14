"""Create namespace-scoped, answer-preserving FAQ question variants."""
from __future__ import annotations

import csv
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path

from .config import ROOT, SOURCES
from .text_utils import normalize

OUT = ROOT / "synthetic_faq.csv"
SYNTHETIC_COUNT = 1000
VALIDATION_SIMILARITY_THRESHOLD = 0.85

OPENERS = (
    "",
    "안녕하세요, ",
    "궁금한 게 있어요. ",
    "문의드립니다. ",
    "도와주세요. ",
    "질문이 있어요. ",
    "혹시 ",
    "알려주세요: ",
    "간단히 질문할게요. ",
    "확인 부탁해요. ",
    "정보를 찾고 있어요. ",
    "관련해서 알려주세요. ",
    "궁금합니다. ",
    "여쭤봐도 될까요? ",
    "도움이 필요해요. ",
    "정확한 안내 부탁해요. ",
)
ENDINGS = (
    "",
    " 알려주세요",
    " 어떻게 되나요?",
    " 궁금합니다.",
    " 부탁드려요.",
    " 좀 알려줘요.",
    " 안내 부탁드립니다.",
    " 알고 싶어요.",
    " 확인하고 싶어요.",
    " 설명해 주세요.",
    " 자세히 알고 싶어요.",
    " 어디서 확인하나요?",
    " 알려주실 수 있나요?",
    " 안내해 주세요.",
    " 방법이 궁금해요.",
    " 정보를 부탁해요.",
)

_SCHOOL_NAMESPACE = "학교 장비 안내"
_TRAIN_NAMESPACE = "기차 예매 안내"

_SCHOOL_QUESTIONS = {
    "hours": ["운영 시간", "운영시간", "문 여는 시간", "몇 시에 열어요", "몇 시까지 운영해요", "운영 시간 안내", "운영하는 시간이 궁금해요", "언제 이용할 수 있나요"],
    "location": ["위치 알려줘", "어디에 있나요", "장비실 위치", "주소가 궁금해요", "몇 층에 있나요", "찾아가는 곳 안내", "어디로 가면 되나요", "위치 안내 부탁해요"],
    "reserve": ["장비 예약 방법", "장비를 예약하고 싶어요", "예약은 어디서 하나요", "장비 이용 신청 방법", "예약 신청하는 법", "실습 장비 예약 안내", "장비를 어떻게 빌리나요", "예약하려면 어떻게 해요"],
    "cancel": ["예약 취소 방법", "예약을 취소하고 싶어요", "신청한 예약 취소는 어디서 하나요", "장비 예약 취소 안내", "예약 취소하는 법", "내 예약을 취소하고 싶어요", "예약 취소는 어떻게 해요", "취소 메뉴가 어디 있나요"],
    "training": ["안전교육 들어야 하나요", "안전교육 이수 여부", "장비 사용 전에 교육이 필요한가요", "온라인 안전교육 안내", "처음 쓰기 전에 교육받아야 하나요", "안전교육은 필수인가요", "장비 교육을 먼저 들어야 해요", "안전교육 관련 안내"],
    "fee": ["장비 이용료 얼마예요", "장비 사용은 무료인가요", "이용 비용이 궁금해요", "장비 이용료 안내", "재료비는 어떻게 하나요", "사용료가 있나요", "장비 대여 비용 알려줘요", "이용 요금 문의"],
}
_DESTINATIONS = {
    "busan": ("부산", "부산역"),
    "daegu": ("대구", "동대구역"),
    "gwangju": ("광주", "광주송정역"),
}
_RAIL_ACTIONS = {
    "book": ["KTX 예매하고 싶어요", "기차표 예약 방법", "승차권 구매 안내", "열차표를 예매하려고 해요", "표를 예약하고 싶습니다", "KTX 표 사는 방법", "기차 예약 도와주세요", "승차권 예매 문의"],
    "schedule": ["KTX 시간표 알려줘", "열차 운행 시간 확인", "출발 시간표가 궁금해요", "기차 몇 시에 있나요", "운행 시각 안내", "열차 시간 확인하고 싶어요", "시간표 조회 부탁해요", "출발 시각을 알고 싶어요"],
    "fare": ["KTX 요금 얼마예요", "열차 운임이 궁금해요", "승차권 가격 확인", "기차표 비용 알려줘요", "일반실 요금 문의", "운임 안내 부탁해요", "표값이 얼마인지 알고 싶어요", "열차 가격 확인하고 싶어요"],
}


def questions_for(namespace: str, intent: str, seed_questions: list[str]) -> list[str]:
    """Use richer examples for current domains and source questions for new ones."""
    if namespace == _SCHOOL_NAMESPACE and intent in _SCHOOL_QUESTIONS:
        bases = _SCHOOL_QUESTIONS[intent]
    elif namespace == _TRAIN_NAMESPACE and "_" in intent:
        action, city = intent.split("_", 1)
        if action in _RAIL_ACTIONS and city in _DESTINATIONS:
            city_name, station = _DESTINATIONS[city]
            bases = [f"{city_name} 가는 {phrase}" for phrase in _RAIL_ACTIONS[action]]
            bases += [f"서울역에서 {station} 가는 {phrase}" for phrase in _RAIL_ACTIONS[action]]
        else:
            bases = seed_questions
    else:
        bases = seed_questions

    variants = []
    seen = set()
    for opener in OPENERS:
        for base in bases:
            for ending in ENDINGS:
                question = f"{opener}{base}{ending}".strip()
                key = normalize(question)
                if key and key not in seen:
                    variants.append(question)
                    seen.add(key)
    return variants


def generate_synthetic(
    output_path: Path = OUT,
    target_count: int = SYNTHETIC_COUNT,
) -> int:
    """Generate deterministic variants for all configured CSV domains.

    Each output row has an explicit namespace so identical intent labels in
    different CSV files cannot transfer synthetic questions across domains.
    """
    answers: dict[tuple[str, str], set[str]] = defaultdict(set)
    seed_questions: dict[tuple[str, str], list[str]] = defaultdict(list)
    occupied: dict[tuple[str, str], set[str]] = defaultdict(set)
    validation_questions: dict[tuple[str, str], list[str]] = defaultdict(list)

    for namespace, (filename, _) in SOURCES.items():
        source_path = ROOT / filename
        if not source_path.is_file():
            raise FileNotFoundError(f"필수 CSV 파일이 없습니다: {filename}")
        with source_path.open(encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            required = {"split", "intent", "question", "answer"}
            if not reader.fieldnames or not required.issubset(reader.fieldnames):
                raise ValueError(f"{filename}에는 split, intent, question, answer 컬럼이 필요합니다.")
            for row in reader:
                split = (row.get("split") or "train").strip().lower()
                if split not in {"train", "test"}:
                    continue
                intent = (row.get("intent") or "").strip()
                question = (row.get("question") or "").strip()
                answer = (row.get("answer") or "").strip()
                if not intent or not question or not answer:
                    raise ValueError(f"{filename}에 빈 intent, question, answer가 있습니다.")
                key = (namespace, intent)
                if split == "test":
                    validation_questions[key].append(normalize(question))
                    continue
                answers[key].add(answer)
                if normalize(question) not in occupied[key]:
                    seed_questions[key].append(question)
                    occupied[key].add(normalize(question))

    conflicts = [key for key, answer_set in answers.items() if len(answer_set) != 1]
    if conflicts:
        labels = [f"{namespace}/{intent}" for namespace, intent in conflicts]
        raise ValueError(f"분야와 의도별 원본 답변이 서로 다릅니다: {', '.join(labels)}")
    groups = sorted(answers)
    if not groups:
        raise ValueError("합성 질문을 만들 train 행이 없습니다.")
    variants = {}
    for key in groups:
        heldout_questions = validation_questions[key]
        candidates = questions_for(key[0], key[1], seed_questions[key])
        variants[key] = [
            candidate
            for candidate in candidates
            if not any(
                SequenceMatcher(None, normalize(candidate), heldout).ratio()
                >= VALIDATION_SIMILARITY_THRESHOLD
                for heldout in heldout_questions
            )
        ]
    cursors = {key: 0 for key in groups}
    rows = []
    for number in range(target_count):
        key = groups[number % len(groups)]
        options = variants[key]
        selected = None
        for offset in range(len(options)):
            index = (cursors[key] + offset) % len(options)
            candidate = options[index]
            normalized = normalize(candidate)
            if normalized not in occupied[key]:
                selected = (index, candidate, normalized)
                break
        if selected is None:
            namespace, intent = key
            raise ValueError(f"{namespace}/{intent}에서 중복 없는 합성 질문을 더 만들 수 없습니다.")

        index, question, normalized = selected
        cursors[key] = index + 1
        occupied[key].add(normalized)
        namespace, intent = key
        rows.append({
            "split": "train",
            "namespace": namespace,
            "intent": intent,
            "question": question,
            "answer": next(iter(answers[key])),
        })

    unique = {(row["namespace"], row["intent"], normalize(row["question"])) for row in rows}
    if len(unique) != target_count:
        raise ValueError(f"중복 제거 후 합성 질문이 {target_count}개가 아닙니다.")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["split", "namespace", "intent", "question", "answer"],
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(rows)
    print(f"{output_path.name}: {len(rows)}개 생성 완료")
    return len(rows)
