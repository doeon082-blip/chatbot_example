"""Command-line entry point for rebuilding the 1,000 synthetic FAQ variants."""
from services.synthetic_service import generate_synthetic


if __name__ == "__main__":
    generate_synthetic()
