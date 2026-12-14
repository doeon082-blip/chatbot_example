from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .config import DB_PATH
from .data_service import build_index
from .synthetic_service import generate_synthetic
from .validation_service import validate_pipeline


@dataclass(frozen=True)
class IndexRefreshResult:
    faq_count: int
    validation: dict[str, Any]


def rebuild_faq_index(
    db_path: Path = DB_PATH,
    n_splits: int = 5,
) -> IndexRefreshResult:
    """Regenerate approved synthetic questions, rebuild the index, and validate it."""
    generate_synthetic()
    faq_count = build_index(db_path)
    validation = validate_pipeline(n_splits=n_splits, db_path=db_path)
    return IndexRefreshResult(faq_count=faq_count, validation=validation)
