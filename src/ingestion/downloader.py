import hashlib, json
from datetime import datetime, timezone
from urllib.parse import urlparse
import requests
import fitz
from src.config import ROOT

def download():
    path = ROOT / "data/source_manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    for doc in manifest:
        url = doc["download_url"]
        allowed = {"nist_ai_100_1":"https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf", "nist_ai_600_1":"https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf"}
        if allowed.get(doc["document_id"]) != url:
            raise ValueError("Unapproved document URL")
        response = requests.get(url, timeout=90, allow_redirects=False)
        response.raise_for_status()
        content = response.content
        if not content.startswith(b"%PDF-"):
            raise ValueError("Downloaded content is not a PDF")
        with fitz.open(stream=content, filetype="pdf") as pdf:
            opening = " ".join(page.get_text() for page in list(pdf)[:5]).lower()
            if doc["document_id"].replace("nist_ai_", "nist ai ").replace("_", "-") not in opening:
                raise ValueError("Document identity verification failed")
        target = ROOT / doc["local_path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        doc["sha256"] = hashlib.sha256(content).hexdigest()
        doc["retrieval_date"] = datetime.now(timezone.utc).date().isoformat()
        print(f"Verified {doc['document_id']}: {doc['sha256']}")
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
