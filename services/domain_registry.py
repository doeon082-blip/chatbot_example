"""Single registry for the CSV domains supported by the chatbot."""
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Literal


@dataclass(frozen=True)
class DomainConfig:
    source_file: str
    description: str
    topic_markers: tuple[str, ...]
    suggested_questions: tuple[str, ...]
    routing: Literal["keywords", "entity_action"]
    intent_cues: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    entity_aliases: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    action_cues: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    mixed_scope_cues: tuple[str, ...] = ("말고", "아니라", "대신", "상관없이", "빼고", "제외하고")
    official_url: str | None = None
    official_link_label: str | None = None
    booking_intents: tuple[str, ...] = ()
    booking_notice: str = ""
    ambiguous_intent_message: str = "한 번에 한 가지씩 물어봐 주세요."
    missing_entity_message: str = "어느 장소인지 함께 알려주세요."
    missing_action_message: str = "어떤 안내가 필요한지 알려주세요."


DOMAIN_CONFIGS: dict[str, DomainConfig] = {
    "학교 장비 안내": DomainConfig(
        source_file="reservation.csv",
        description="운영 시간, 위치, 예약 방법 같은 학교 장비 안내를 찾아볼게요.",
        topic_markers=("학교", "장비", "실습포털", "안전교육", "창의관", "메이커스페이스"),
        suggested_questions=(
            "장비 운영 시간 알려줘",
            "장비 예약은 어디서 해?",
            "안전교육을 들어야 해?",
        ),
        routing="keywords",
        intent_cues={
            "cancel": ("취소", "철회"),
            "training": ("안전교육", "교육", "안전수칙", "처음사용", "처음쓰", "처음이용", "첫사용"),
            "fee": ("이용료", "요금", "비용", "무료", "유료", "재료", "사용료", "얼마", "돈내야", "돈내"),
            "hours": ("운영시간", "운영", "여는시간", "닫는시간", "이용가능시간", "언제이용", "몇시", "개방시간"),
            "location": ("위치", "주소", "장소", "건물", "몇층", "몇호", "어디에", "어디예요", "어디있", "어디로가", "찾아가는곳", "찾아가는길"),
            "reserve": ("예약", "신청", "빌리"),
        },
        booking_intents=("reserve",),
        booking_notice="\n\n참고: 예약 방법을 안내할 수 있지만, 실제 예약·결제·발권은 대신 처리하지 못해.",
        ambiguous_intent_message="한 번에 한 가지씩 물어봐 주면 더 정확히 찾아줄게! 예약, 위치, 운영 시간, 안전교육, 이용료 중 하나를 골라줘.",
    ),
    "기차 예매 안내": DomainConfig(
        source_file="ticketing.csv",
        description="기차 시간표, 요금과 예매 방법을 찾아볼게요.",
        topic_markers=("ktx", "srt", "기차", "열차", "승차권", "기차표", "기차역", "열차표", "부산", "부산역", "대구", "동대구", "광주", "광주송정"),
        suggested_questions=(
            "부산행 KTX 예매 방법을 알려줘",
            "대구행 시간표 알려줘",
            "광주 가는 요금이 궁금해",
        ),
        routing="entity_action",
        entity_aliases={
            "busan": ("부산역", "부산"),
            "daegu": ("동대구", "대구"),
            "gwangju": ("광주송정", "광주"),
        },
        action_cues={
            "schedule": ("시간표", "운행", "출발시간", "출발시각", "열차시간", "열차편", "시간확인", "막차", "첫차", "몇시", "언제출발", "오전", "오후", "아침", "저녁"),
            "fare": ("요금", "운임", "가격", "비용", "표값", "얼마", "요금표"),
            "book": ("예매", "예약", "구매", "사고싶", "끊고싶", "표끊", "표사는방법", "표사고", "표구입", "표두장", "표한장", "표한"),
        },
        official_url="https://www.korail.com/ticket/reserve",
        official_link_label="코레일 승차권·열차 정보 확인",
        booking_intents=("book_",),
        booking_notice="\n\n참고: 예약 방법을 안내할 수 있지만, 실제 예약·결제·발권은 대신 처리하지 못해.",
        ambiguous_intent_message="예매, 시간표, 요금 중 한 가지를 골라서 물어봐 주면 더 정확히 안내할게!",
        missing_entity_message="현재는 한 곳의 목적지 안내만 할 수 있어. 부산·대구·광주 중 한 곳을 골라줘!",
        missing_action_message="예매, 시간표, 요금 중 어떤 안내가 필요해?",
    ),
}
