from .domain_registry import DOMAIN_CONFIGS, DomainConfig
from .text_utils import normalize


def classify_intent(query: str, namespace: str) -> tuple[str | None, str | None]:
    """Route a question using the selected domain's registered rules."""
    profile = DOMAIN_CONFIGS.get(namespace)
    if profile is None:
        return None, "안내 분야를 먼저 선택해 줘."

    text = normalize(query)
    wrong_domain = _other_domain_match(text, namespace)
    if wrong_domain:
        return None, f"이 질문은 {wrong_domain}에 가까워 보여. 왼쪽에서 해당 분야를 선택해 줄래?"
    if any(normalize(cue) in text for cue in profile.mixed_scope_cues):
        return None, profile.ambiguous_intent_message
    if profile.routing == "entity_action":
        return _classify_route(text, profile)
    return _classify_keyword_intent(text, profile)


def _other_domain_match(text: str, selected_namespace: str) -> str | None:
    for namespace, profile in DOMAIN_CONFIGS.items():
        if namespace == selected_namespace:
            continue
        if any(normalize(marker) in text for marker in profile.topic_markers):
            return namespace
    return None


def _classify_keyword_intent(
    text: str,
    profile: DomainConfig,
) -> tuple[str | None, str | None]:
    matches = [
        intent
        for intent, cues in profile.intent_cues.items()
        if any(normalize(cue) in text for cue in cues)
    ]
    if "cancel" in matches:
        matches = ["cancel"]
    elif "reserve" in matches and "location" in matches:
        matches.remove("location")
    if len(matches) > 1:
        return None, profile.ambiguous_intent_message
    return (matches[0], None) if matches else (None, None)


def _classify_route(text: str, profile: DomainConfig) -> tuple[str | None, str | None]:
    entities = {
        entity
        for entity, aliases in profile.entity_aliases.items()
        if any(normalize(alias) in text for alias in aliases)
    }
    actions = [
        action
        for action, cues in profile.action_cues.items()
        if any(normalize(cue) in text for cue in cues)
    ]
    if len(entities) > 1:
        return None, profile.missing_entity_message
    if len(actions) > 1:
        return None, profile.ambiguous_intent_message
    if not entities and actions:
        return None, profile.missing_entity_message
    if entities and not actions:
        return None, profile.missing_action_message
    if not entities and not actions:
        return None, f"{profile.missing_entity_message} {profile.missing_action_message}"
    return f"{actions[0]}_{next(iter(entities))}", None
