from pathlib import Path

from .domain_registry import DOMAIN_CONFIGS

ROOT = Path(__file__).resolve().parent.parent
SOURCES = {
    namespace: (config.source_file, namespace)
    for namespace, config in DOMAIN_CONFIGS.items()
}
SYNTHETIC_SOURCE = "synthetic_faq.csv"
DB_PATH = ROOT / "faq_vectors.sqlite3"
