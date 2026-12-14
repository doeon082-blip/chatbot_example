"""Backward-compatible public imports; new code should import from services."""
from services.config import DB_PATH, ROOT, SOURCES, SYNTHETIC_SOURCE
from services.data_service import build_index, ensure_index
from services.intent_service import classify_intent
from services.retrieval_service import evaluate_holdout, search
from services.text_utils import char_vector as vectorize
from services.text_utils import normalize
from services.validation_service import evaluate_stratified_kfold

__all__ = [
    "DB_PATH", "ROOT", "SOURCES", "SYNTHETIC_SOURCE", "build_index", "ensure_index",
    "classify_intent", "evaluate_holdout", "evaluate_stratified_kfold", "search", "vectorize", "normalize",
]
