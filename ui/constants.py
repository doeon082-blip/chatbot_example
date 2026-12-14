from services.domain_registry import DOMAIN_CONFIGS

WELCOME_MESSAGES = (
    "안녕! 도언이야 🐰 어떤 안내가 궁금해? 아래 예시를 눌러도 좋아!",
    "반가워! 오늘은 어떤 걸 같이 알아볼까? 🌷 궁금한 내용을 편하게 적어줘!",
    "어서 와~ 🍀 안내 분야를 고른 다음 질문하면 자료에서 찾아볼게!",
    "안녕안녕! 🧸 질문이 잘 안 떠오르면 아래 귀여운 예시 버튼부터 눌러봐!",
    "도언 등장! ✨ 자료에 없는 건 아는 척하지 않고 모른다고 말해줄게. 무엇이 궁금해?",
)

SUGGESTED_QUESTIONS = {
    namespace: config.suggested_questions
    for namespace, config in DOMAIN_CONFIGS.items()
}
