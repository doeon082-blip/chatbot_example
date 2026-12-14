from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path

import pandas as pd

from .config import DB_PATH, ROOT, SOURCES, SYNTHETIC_SOURCE
from .text_utils import char_vector, normalize


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    frame = pd.read_csv(path, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    return frame.to_dict(orient="records")


def _source_training_rows(namespace: str) -> list[dict[str, str]]:
    filename = SOURCES[namespace][0]
    rows = read_csv_rows(ROOT / filename)
    if not rows or not {"split", "intent", "question", "answer"}.issubset(rows[0]):
        raise ValueError(f"{filename}에는 split, intent, question, answer 컬럼이 필요합니다.")
    return [row for row in rows if row["split"].strip().lower() == "train"]


def read_records() -> list[tuple[str, str, str, str, str]]:
    source_rows_by_namespace = {
        namespace: _source_training_rows(namespace)
        for namespace in SOURCES
    }
    canonical_answers_by_namespace = {}
    intent_owners: dict[str, set[str]] = {}
    for namespace, rows in source_rows_by_namespace.items():
        answer_sets: dict[str, set[str]] = {}
        for row in rows:
            answer_sets.setdefault(row["intent"].strip(), set()).add(row["answer"].strip())
        conflicts = [intent for intent, answers in answer_sets.items() if len(answers) != 1]
        if conflicts:
            raise ValueError(f"{namespace} CSV에서 의도별 답변이 서로 다릅니다: {', '.join(conflicts)}")
        canonical_answers = {intent: next(iter(answers)) for intent, answers in answer_sets.items()}
        canonical_answers_by_namespace[namespace] = canonical_answers
        for intent in canonical_answers:
            intent_owners.setdefault(intent, set()).add(namespace)

    synthetic_path = ROOT / SYNTHETIC_SOURCE
    synthetic_rows = read_csv_rows(synthetic_path) if synthetic_path.exists() else []
    required = {"split", "intent", "question", "answer"}
    if synthetic_rows and not required.issubset(synthetic_rows[0]):
        raise ValueError(f"{SYNTHETIC_SOURCE}에는 split, intent, question, answer 컬럼이 필요합니다.")
    has_synthetic_namespace = bool(synthetic_rows and "namespace" in synthetic_rows[0])
    if has_synthetic_namespace:
        unknown_namespaces = {
            row["namespace"].strip()
            for row in synthetic_rows
            if row["namespace"].strip() not in SOURCES
        }
        if unknown_namespaces:
            raise ValueError(
                f"{SYNTHETIC_SOURCE}에 등록되지 않은 분야가 있습니다: "
                f"{', '.join(sorted(unknown_namespaces))}"
            )

    records = []
    for namespace, (filename, _) in SOURCES.items():
        canonical_answers = canonical_answers_by_namespace[namespace]
        seen: set[tuple[str, str]] = set()
        files = (
            (filename, source_rows_by_namespace[namespace]),
            (SYNTHETIC_SOURCE, synthetic_rows),
        )
        for source_name, rows in files:
            for row in rows:
                if row["split"].strip().lower() != "train":
                    continue
                intent = row["intent"].strip()
                question, answer = row["question"].strip(), row["answer"].strip()
                if source_name == SYNTHETIC_SOURCE:
                    row_namespace = row.get("namespace", "").strip()
                    if has_synthetic_namespace and row_namespace != namespace:
                        continue
                    if not has_synthetic_namespace and intent_owners.get(intent) != {namespace}:
                        continue
                    if intent not in canonical_answers:
                        continue
                if not question or not answer or not intent:
                    raise ValueError(f"{source_name}에 빈 intent, question, answer가 있습니다.")
                if answer != canonical_answers.get(intent):
                    raise ValueError(f"{source_name}의 '{intent}' 답변이 원본 CSV와 일치하지 않습니다.")
                key = (intent, normalize(question))
                if key in seen:
                    continue
                seen.add(key)
                records.append((namespace, intent, question, answer, source_name))
    return records


def source_fingerprint() -> str:
    digest = hashlib.sha256()
    paths = [ROOT / value[0] for value in SOURCES.values()]
    synthetic_path = ROOT / SYNTHETIC_SOURCE
    if synthetic_path.exists():
        paths.append(synthetic_path)
    for path in paths:
        digest.update(path.name.encode("utf-8"))
        digest.update(path.read_bytes())
    return digest.hexdigest()


def build_index(db_path: Path = DB_PATH) -> int:
    records = read_records()
    return write_index(records, db_path, source_fingerprint())


def write_index(
    records: list[tuple[str, str, str, str, str]],
    db_path: Path,
    fingerprint: str | None = None,
) -> int:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    try:
        with connection:
            connection.execute("CREATE TABLE IF NOT EXISTS faq (id INTEGER PRIMARY KEY, namespace TEXT, intent TEXT, question TEXT, answer TEXT, source TEXT, vector TEXT)")
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_faq_namespace_intent ON faq(namespace, intent)"
            )
            connection.execute("DELETE FROM faq")
            for namespace, intent, question, answer, source in records:
                vector = json.dumps(dict(char_vector(question)), ensure_ascii=False)
                connection.execute(
                    "INSERT INTO faq(namespace,intent,question,answer,source,vector) VALUES(?,?,?,?,?,?)",
                    (namespace, intent, question, answer, source, vector),
                )
            if fingerprint is not None:
                connection.execute("CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
                connection.execute(
                    "INSERT INTO metadata(key,value) VALUES('source_fingerprint',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                    (fingerprint,),
                )
    finally:
        connection.close()
    return len(records)


def ensure_index(db_path: Path = DB_PATH) -> int:
    current = source_fingerprint()
    if db_path.exists():
        try:
            with sqlite3.connect(db_path) as connection:
                row = connection.execute("SELECT value FROM metadata WHERE key='source_fingerprint'").fetchone()
                if row and row[0] == current:
                    return connection.execute("SELECT COUNT(*) FROM faq").fetchone()[0]
        except sqlite3.Error:
            pass
    from .synthetic_service import generate_synthetic

    generate_synthetic()
    return build_index(db_path)
