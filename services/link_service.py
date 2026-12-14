from urllib.parse import urlencode

from .domain_registry import DOMAIN_CONFIGS
from .text_utils import normalize


def build_help_links(question: str, namespace: str) -> list[dict[str, str]]:
    """Return registered official and search links without constructing portal URLs."""
    text = normalize(question)
    profile = DOMAIN_CONFIGS.get(namespace)
    if profile is None or not profile.official_url:
        profile = next(
            (
                candidate
                for candidate in DOMAIN_CONFIGS.values()
                if any(normalize(marker) in text for marker in candidate.topic_markers)
                and candidate.official_url
            ),
            profile,
        )
    links = []
    if profile and profile.official_url and profile.official_link_label:
        links.append({"label": profile.official_link_label, "url": profile.official_url})
    params = urlencode({"query": question.strip()})
    links.append({"label": "네이버에서 관련 내용 검색", "url": f"https://search.naver.com/search.naver?{params}"})
    return links
