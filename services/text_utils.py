from __future__ import annotations

import re
from collections import Counter


def normalize(text: str) -> str:
    return re.sub(r"[^가-힣a-z0-9]+", "", text.casefold())


def word_text(text: str) -> str:
    return " ".join(re.sub(r"[^가-힣a-z0-9\s]", " ", text.casefold()).split())


def char_vector(text: str) -> Counter[str]:
    value = normalize(text)
    if len(value) < 2:
        return Counter({value: 1}) if value else Counter()
    grams = [value[i:i + 2] for i in range(len(value) - 1)]
    grams.extend(value[i:i + 3] for i in range(len(value) - 2))
    return Counter(grams)
