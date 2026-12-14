from __future__ import annotations

import json
import math
import sqlite3
from functools import lru_cache
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .config import DB_PATH, ROOT, SOURCES
from .data_service import ensure_index, read_csv_rows
from .intent_service import classify_intent
from .text_utils import char_vector, normalize, word_text

MIN_MATCH_SCORE = 0.08


@lru_cache(maxsize=32)
def _fit_question_vectors(questions: tuple[str, ...]):
    char_vectorizer = TfidfVectorizer(analyzer="char", ngram_range=(2, 5), sublinear_tf=True)
    char_documents = char_vectorizer.fit_transform(questions)
    word_vectorizer = TfidfVectorizer(
        analyzer="word", tokenizer=str.split, token_pattern=None,
        lowercase=False, ngram_range=(1, 2), sublinear_tf=True,
    )
    word_documents = [word_text(question) for question in questions]
    word_matrix = word_vectorizer.fit_transform(word_documents)
    return char_vectorizer, char_documents, word_vectorizer, word_matrix


def search(
    query: str,
    namespace: str,
    db_path: Path = DB_PATH,
    intent: str | None = None,
    ensure_fresh: bool = True,
) -> tuple[str | None, float, str | None]:
    # Retrieval without a validated intent can select a fluent but unrelated
    # FAQ, so every user-facing answer must pass the domain/intent router.
    if not intent:
        return None, 0.0, None
    if ensure_fresh:
        ensure_index(db_path)
    connection = sqlite3.connect(db_path)
    try:
        rows = connection.execute(
            "SELECT question,answer,vector FROM faq WHERE namespace=? AND intent=?",
            (namespace, intent),
        ).fetchall()
    finally:
        connection.close()
    query_key = normalize(query)
    if not query_key or not rows:
        return None, 0.0, None

    exact = [(question, answer) for question, answer, _ in rows if normalize(question) == query_key]
    if exact:
        exact_answers = {answer for _, answer in exact}
        return (exact[0][1], 1.0, exact[0][0]) if len(exact_answers) == 1 else (None, 1.0, None)

    questions = tuple(question for question, _, _ in rows)
    char_vectorizer, char_documents, word_vectorizer, word_matrix = _fit_question_vectors(questions)
    char_query = char_vectorizer.transform([query])
    char_scores = cosine_similarity(char_query, char_documents).ravel()
    word_query = word_vectorizer.transform([word_text(query)])
    word_scores = cosine_similarity(word_query, word_matrix).ravel()

    query_terms = set(word_text(query).split())
    query_vector = char_vector(query)
    query_norm = math.sqrt(sum(value * value for value in query_vector.values()))
    ranked = []
    for index, (question, answer, raw) in enumerate(rows):
        doc = json.loads(raw)
        denominator = query_norm * math.sqrt(sum(value * value for value in doc.values()))
        ngram_score = (
            sum(value * doc.get(token, 0) for token, value in query_vector.items()) / denominator
            if denominator else 0.0
        )
        doc_terms = set(word_text(question).split())
        term_coverage = len(query_terms & doc_terms) / len(query_terms) if query_terms else 0.0
        score = (
            0.55 * char_scores[index]
            + 0.25 * word_scores[index]
            + 0.15 * term_coverage
            + 0.05 * ngram_score
        )
        ranked.append((float(score), question, answer))

    ranked.sort(reverse=True)
    score, question, _ = ranked[0]
    # The index validator guarantees a single canonical answer per intent.
    # Similarity selects an example question to show as evidence; it does not
    # override the intent's source answer.
    canonical_answers = {row[1] for row in rows}
    if len(canonical_answers) != 1:
        return None, score, None
    if score < MIN_MATCH_SCORE:
        return None, score, None
    return next(iter(canonical_answers)), score, question


def evaluate_holdout(db_path: Path = DB_PATH) -> tuple[int, int]:
    """Exact-answer score on original CSV test rows, which are excluded from the index."""
    total = correct = 0
    for namespace, (filename, _) in SOURCES.items():
        rows = [row for row in read_csv_rows(ROOT / filename) if row.get("split", "").strip().lower() == "test"]
        for row in rows:
            total += 1
            intent, clarification = classify_intent(row["question"], namespace)
            if not clarification and intent is not None:
                answer, _, _ = search(row["question"], namespace, db_path, intent)
                correct += answer == row["answer"].strip()
    return correct, total
