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
    records = []
    for namespace in SOURCES:
        source_rows = _source_training_rows(namespace)
        answer_sets: dict[str, set[str]] = {}
        for row in source_rows:
            answer_sets.setdefault(row["intent"].strip(), set()).add(row["answer"].strip())
        conflicts = [intent for intent, answers in answer_sets.items() if len(answers) != 1]
        if conflicts:
            raise ValueError(f"{namespace} CSV에서 의도별 답변이 서로 다릅니다: {', '.join(conflicts)}")
        canonical_answers = {intent: next(iter(answers)) for intent, answers in answer_sets.items()}
        files = (SOURCES[namespace][0], SYNTHETIC_SOURCE)
        seen: set[tuple[str, str]] = set()
        for filename in files:
            path = ROOT / filename
            if not path.exists():
                if filename == SYNTHETIC_SOURCE:
                    continue
                raise FileNotFoundError(f"필수 CSV 파일이 없습니다: {filename}")
            rows = read_csv_rows(path)
            if not rows or not {"split", "intent", "question", "answer"}.issubset(rows[0]):
                raise ValueError(f"{filename}에는 split, intent, question, answer 컬럼이 필요합니다.")
            for row in rows:
                if row["split"].strip().lower() != "train":
                    continue
                intent = row["intent"].strip()
                question, answer = row["question"].strip(), row["answer"].strip()
                if filename == SYNTHETIC_SOURCE and intent not in canonical_answers:
                    continue
                if not question or not answer or not intent:
                    raise ValueError(f"{filename}에 빈 intent, question, answer가 있습니다.")
                if answer != canonical_answers.get(intent):
                    raise ValueError(f"{filename}의 '{intent}' 답변이 원본 CSV와 일치하지 않습니다.")
                key = (intent, normalize(question))
                if key in seen:
                    continue
                seen.add(key)
                records.append((namespace, intent, question, answer, filename))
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
