import os
from pathlib import Path
from dotenv import load_dotenv
ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
MODEL = "sentence-transformers/all-MiniLM-L6-v2"
COLLECTION = "nist_governance"
MAX_DISTANCE = float(os.getenv("RETRIEVAL_MAX_DISTANCE", "0.8"))
