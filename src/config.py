"""Configuration constants and environment checks for RAG Poisoning Lab."""
from pathlib import Path
import psutil

# Reproducibility seed
SEED: int = 42

# Dynamic RAM check for LLM sizing
TOTAL_RAM_GB: float = psutil.virtual_memory().total / (1024 ** 3)
OLLAMA_MODEL: str = "llama3.2:3b" if TOTAL_RAM_GB >= 7.5 else "llama3.2:1b"

# Embedding Model
EMBED_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"

# Absolute Directory Paths
BASE_DIR: Path = Path(__file__).resolve().parent.parent
DATA_DIR: Path = BASE_DIR / "data"
RAW_DATA_DIR: Path = DATA_DIR / "raw"
PROCESSED_DATA_DIR: Path = DATA_DIR / "processed"
CHROMA_DIR: Path = DATA_DIR / "chroma_db"
RESULTS_DIR: Path = BASE_DIR / "results"
MODELS_DIR: Path = RESULTS_DIR / "models"
FIGURES_DIR: Path = BASE_DIR / "evidence" / "figures"
SCREENSHOTS_DIR: Path = BASE_DIR / "evidence" / "screenshots"
REPORT_DIR: Path = BASE_DIR / "report"
PRESENTATION_DIR: Path = BASE_DIR / "presentation"
PRESENTATION_DATA_PATH: Path = PRESENTATION_DIR / "data" / "presentation_data.json"

# Ensure runtime directories exist
for _path in [DATA_DIR, RAW_DATA_DIR, PROCESSED_DATA_DIR, CHROMA_DIR,
             RESULTS_DIR, MODELS_DIR, FIGURES_DIR, SCREENSHOTS_DIR,
             REPORT_DIR, PRESENTATION_DIR, PRESENTATION_DATA_PATH.parent]:
    _path.mkdir(parents=True, exist_ok=True)
