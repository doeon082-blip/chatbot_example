from dataclasses import dataclass

from .domain_registry import DOMAIN_CONFIGS
from .intent_service import classify_intent
from .input_safety_service import inspect_input
from .llm_service import generate_general_reply
from .link_service import build_help_links
from .retrieval_service import search
from .text_utils import normalize

UNKNOWN_ANSWER = "미안, 이 내용은 안내 자료에서 찾지 못해서 모르겠어. 잘못 안내하지 않도록 추측해서 답하지 않을게. 아래 링크에서 확인해 줘."


@dataclass(frozen=True)
class ChatAnswer:
    text: str
    score: float | None = None
    matched_question: str | None = None
    source_label: str | None = None
    intent: str | None = None
    outcome: str = "clarification"
    links: list[dict[str, str]] | None = None


def answer_question(
    question: str,
    namespace: str,
    history: list[dict[str, str]] | None = None,
) -> ChatAnswer:
    safe_outcome, refusal = inspect_input(question)
    if refusal:
        return ChatAnswer(refusal, outcome=safe_outcome or "no_match")
    intent, clarification = classify_intent(question, namespace)
    if clarification:
        return ChatAnswer(
            "미안, 질문이 모호해서 지금은 정확한 답을 모르겠어. "
            + clarification
            + " 아래 링크에서 확인해 볼 수도 있어.",
            intent=intent, outcome="clarification",
            links=build_help_links(question, namespace),
        )
    if intent is None:
        normalized_question = normalize(question)
        profile = DOMAIN_CONFIGS.get(namespace)
        if profile and any(normalize(marker) in normalized_question for marker in profile.topic_markers):
            return ChatAnswer(
                UNKNOWN_ANSWER,
                outcome="no_match",
                links=build_help_links(question, namespace),
            )
        # Greetings remain usable even if the local model is stopped.
        if normalize(question) in {"안녕", "안녕하세요", "하이", "hello", "hi", "반가워", "반가워요"}:
            return ChatAnswer(
                "안녕! 나는 도언이야. 궁금한 걸 편하게 물어봐.",
                outcome="general_chat",
            )
        # Only carry ordinary conversation from the currently selected domain.
        # FAQ answers and turns from another domain must not enter LLM context.
        general_history = [
            {"role": item["role"], "content": item["content"]}
            for item in (history or [])
            if item.get("namespace") == namespace
            and item.get("context_scope") == "general_chat"
            and item.get("role") in {"user", "assistant"}
            and isinstance(item.get("content"), str)
        ][-4:]
        general_reply = generate_general_reply(question, general_history)
        if general_reply:
            return ChatAnswer(general_reply, outcome="general_chat")
        return ChatAnswer(
            UNKNOWN_ANSWER,
            outcome="no_match",
            links=build_help_links(question, namespace),
        )
    answer, score, matched_question = search(question, namespace, intent=intent)
    if answer is None:
        return ChatAnswer(
            UNKNOWN_ANSWER,
            intent=intent,
            outcome="no_match",
            links=build_help_links(question, namespace),
        )
    profile = DOMAIN_CONFIGS.get(namespace)
    links = build_help_links(question, namespace) if profile and profile.official_url else []
    return ChatAnswer(
        answer + _booking_limit_notice(namespace, intent), score=float(score), matched_question=matched_question,
        source_label=namespace, intent=intent, outcome="answered", links=links,
    )


def _booking_limit_notice(namespace: str, intent: str) -> str:
    profile = DOMAIN_CONFIGS.get(namespace)
    if profile and any(intent == prefix or intent.startswith(prefix) for prefix in profile.booking_intents):
        return profile.booking_notice
    return ""
