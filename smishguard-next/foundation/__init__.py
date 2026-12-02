"""SmishGuard Team 5: SMS classification and optional destination evidence."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = ROOT / "models" / "text_classifier.json"
__version__ = "1.0.0"
