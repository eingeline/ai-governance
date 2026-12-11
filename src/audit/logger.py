import json, sqlite3
from datetime import datetime, timezone
from src.config import ROOT

def connect():
    path = ROOT / "logs/audit.sqlite"; path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE IF NOT EXISTS audit (request_id TEXT, timestamp TEXT, mode TEXT, model TEXT, prompt_version TEXT, kb_version TEXT, source_ids TEXT, retrieval_config TEXT, validation TEXT, guardrail TEXT, latency REAL, input_tokens INTEGER, output_tokens INTEGER, error_category TEXT, status TEXT)")
    columns = {row[1] for row in db.execute("PRAGMA table_info(audit)")}
    if "diagnostics" not in columns:
        try: db.execute("ALTER TABLE audit ADD COLUMN diagnostics TEXT")
        except sqlite3.OperationalError:
            if "diagnostics" not in {row[1] for row in db.execute("PRAGMA table_info(audit)")}: raise
    return db

def log(event):
    keys = ["request_id", "timestamp", "mode", "model", "prompt_version", "kb_version", "source_ids", "retrieval_config", "validation", "guardrail", "latency", "input_tokens", "output_tokens", "error_category", "status", "diagnostics"]
    event.setdefault("timestamp", datetime.now(timezone.utc).isoformat())
    with connect() as db: db.execute("INSERT INTO audit (" + ",".join(keys) + ") VALUES (" + ",".join("?" for _ in keys) + ")", [json.dumps(event.get(k)) if isinstance(event.get(k), (dict,list)) else event.get(k) for k in keys])
