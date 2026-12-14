"""Generate 1,000 safe paraphrase questions from the existing FAQ facts."""
from __future__ import annotations

import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "synthetic_faq.csv"


def normalize(text: str) -> str:
    return re.sub(r"[^가-힣a-z0-9]+", "", text.casefold())

OPENERS = ["", "안녕하세요, ", "궁금한 게 있어요. ", "문의드립니다. ", "도와주세요. ", "질문이 있어요. ", "혹시 ", "알려주세요: "]
ENDINGS = ["", " 알려주세요", " 어떻게 되나요?", " 궁금합니다.", " 부탁드려요.", " 좀 알려줘요.", " 안내 부탁드립니다.", " 알고 싶어요.", " 확인하고 싶어요."]

SCHOOL = {
    "hours": ["운영 시간", "운영시간", "문 여는 시간", "몇 시에 열어요", "몇 시까지 운영해요", "운영 시간 안내", "운영하는 시간이 궁금해요", "언제 이용할 수 있나요"],
    "location": ["위치 알려줘", "어디에 있나요", "장비실 위치", "주소가 궁금해요", "몇 층에 있나요", "찾아가는 곳 안내", "어디로 가면 되나요", "위치 안내 부탁해요"],
    "reserve": ["장비 예약 방법", "장비를 예약하고 싶어요", "예약은 어디서 하나요", "장비 이용 신청 방법", "예약 신청하는 법", "실습 장비 예약 안내", "장비를 어떻게 빌리나요", "예약하려면 어떻게 해요"],
    "cancel": ["예약 취소 방법", "예약을 취소하고 싶어요", "신청한 예약 취소는 어디서 하나요", "장비 예약 취소 안내", "예약 취소하는 법", "내 예약을 취소하고 싶어요", "예약 취소는 어떻게 해요", "취소 메뉴가 어디 있나요"],
    "training": ["안전교육 들어야 하나요", "안전교육 이수 여부", "장비 사용 전에 교육이 필요한가요", "온라인 안전교육 안내", "처음 쓰기 전에 교육받아야 하나요", "안전교육은 필수인가요", "장비 교육을 먼저 들어야 해요", "안전교육 관련 안내"],
    "fee": ["장비 이용료 얼마예요", "장비 사용은 무료인가요", "이용 비용이 궁금해요", "장비 이용료 안내", "재료비는 어떻게 하나요", "사용료가 있나요", "장비 대여 비용 알려줘요", "이용 요금 문의"],
}

DESTINATIONS = {
    "busan": ("부산", "부산역"),
    "daegu": ("대구", "동대구역"),
    "gwangju": ("광주", "광주송정역"),
}
RAIL_ACTIONS = {
    "book": ["KTX 예매하고 싶어요", "기차표 예약 방법", "승차권 구매 안내", "열차표를 예매하려고 해요", "표를 예약하고 싶습니다", "KTX 표 사는 방법", "기차 예약 도와주세요", "승차권 예매 문의"],
    "schedule": ["KTX 시간표 알려줘", "열차 운행 시간 확인", "출발 시간표가 궁금해요", "기차 몇 시에 있나요", "운행 시각 안내", "열차 시간 확인하고 싶어요", "시간표 조회 부탁해요", "출발 시각을 알고 싶어요"],
    "fare": ["KTX 요금 얼마예요", "열차 운임이 궁금해요", "승차권 가격 확인", "기차표 비용 알려줘요", "일반실 요금 문의", "운임 안내 부탁해요", "표값이 얼마인지 알고 싶어요", "열차 가격 확인하고 싶어요"],
}


def questions_for(intent: str) -> list[str]:
    if intent in SCHOOL:
        bases = SCHOOL[intent]
    else:
        action, city = intent.split("_", 1)
        city_name, station = DESTINATIONS[city]
        bases = [f"{city_name} 가는 {phrase}" for phrase in RAIL_ACTIONS[action]]
        bases += [f"서울역에서 {station} 가는 {phrase}" for phrase in RAIL_ACTIONS[action]]
    result = []
    seen = set()
    for opener in OPENERS:
        for base in bases:
            for ending in ENDINGS:
                question = f"{opener}{base}{ending}".strip()
                key = normalize(question)
                if key and key not in seen:
                    result.append(question)
                    seen.add(key)
    return result


def generate_synthetic() -> None:
    answer_sets: dict[str, set[str]] = {}
    for filename in ("reservation.csv", "ticketing.csv"):
        with (ROOT / filename).open(encoding="utf-8-sig", newline="") as file:
            for row in csv.DictReader(file):
                if row.get("split", "train").strip().lower() == "train":
                    answer_sets.setdefault(row["intent"].strip(), set()).add(row["answer"].strip())
    conflicts = [intent for intent, answers in answer_sets.items() if len(answers) != 1]
    if conflicts:
        raise ValueError(f"의도별 원본 답변이 일치하지 않습니다: {', '.join(conflicts)}")
    source_answers = {intent: next(iter(answers)) for intent, answers in answer_sets.items()}
    intents = sorted(source_answers)
    variants_by_intent = {intent: questions_for(intent) for intent in intents}
    occupied = {intent: set() for intent in intents}
    for filename in ("reservation.csv", "ticketing.csv"):
        with (ROOT / filename).open(encoding="utf-8-sig", newline="") as file:
            for row in csv.DictReader(file):
                if row.get("split", "train").strip().lower() == "train":
                    occupied[row["intent"]].add(normalize(row["question"]))
    cursors = {intent: 0 for intent in intents}
    rows = []
    for number in range(1000):
        intent = intents[number % len(intents)]
        variants = variants_by_intent[intent]
        while normalize(variants[cursors[intent] % len(variants)]) in occupied[intent]:
            cursors[intent] += 1
        question = variants[cursors[intent] % len(variants)]
        cursors[intent] += 1
        occupied[intent].add(normalize(question))
        rows.append({"split": "train", "intent": intent, "question": question, "answer": source_answers[intent]})
    if len({(r["intent"], normalize(r["question"])) for r in rows}) != 1000:
        raise ValueError("합성 질문 중복이 있어 1,000개를 만들지 못했습니다.")
    with OUT.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["split", "intent", "question", "answer"],
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(rows)
    print(f"{OUT.name}: {len(rows)}개 생성 완료")


def main() -> None:
    generate_synthetic()


if __name__ == "__main__":
    main()
