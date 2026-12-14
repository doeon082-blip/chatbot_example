from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCES = {
    "학교 장비 안내": ("reservation.csv", "학교 장비 안내"),
    "기차 예매 안내": ("ticketing.csv", "기차 예매 안내"),
}
SYNTHETIC_SOURCE = "synthetic_faq.csv"
DB_PATH = ROOT / "faq_vectors.sqlite3"
