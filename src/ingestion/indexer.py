import hashlib, json, re
import fitz
from src.config import ROOT, MODEL, COLLECTION

def chunks(text, tokenizer, size=200, overlap=40):
    ids = tokenizer.encode(text, add_special_tokens=False)
    if not 0 <= overlap < size:
        raise ValueError("Invalid overlap")
    for start in range(0, len(ids), size-overlap):
        part = ids[start:start+size]
        if not part: break
        yield tokenizer.decode(part, skip_special_tokens=True)
        if start+size >= len(ids): break

def ingest(rebuild=False):
    import chromadb
    from sentence_transformers import SentenceTransformer
    manifest = json.loads((ROOT / "data/source_manifest.json").read_text(encoding="utf-8"))
    for doc in manifest:
        path = ROOT / doc["local_path"]
        if not path.exists() or not doc["sha256"] or hashlib.sha256(path.read_bytes()).hexdigest() != doc["sha256"]:
            raise ValueError(f"Missing or changed PDF: {path}; run download first")
    model = SentenceTransformer(MODEL, device="cpu")
    if 202 > model.max_seq_length:
        raise ValueError("Chunk size exceeds embedding model sequence length")
    client = chromadb.PersistentClient(path=str(ROOT / "data/vector_store"))
    if rebuild:
        try: client.delete_collection(COLLECTION)
        except ValueError: pass
    collection = client.get_or_create_collection(COLLECTION, metadata={"hnsw:space":"cosine"})
    for doc in manifest:
        previous = collection.get(where={"document_id":doc["document_id"]}, include=["metadatas"])
        if previous["ids"]:
            if any(m.get("document_checksum") != doc["sha256"] for m in previous["metadatas"]):
                raise ValueError("Document changed; explicitly run ingestion with --rebuild")
            print(f"Rechecking deterministic chunks: {doc['document_id']}")
        records = []
        with fitz.open(ROOT / doc["local_path"]) as pdf:
            for page_index, page in enumerate(pdf):
                text = re.sub(r"\s+", " ", page.get_text()).strip()
                for i, chunk in enumerate(chunks(text, model.tokenizer)):
                    checksum = hashlib.sha256(chunk.encode()).hexdigest()
                    cid = f"{doc['document_id']}_p{page_index+1}_{i}_{checksum[:10]}"
                    meta = {"document_id":doc["document_id"], "title":doc["title"], "version":doc["version"], "page":page_index+1, "section":"", "source_url":doc["source_url"], "chunk_index":i, "checksum":checksum, "document_checksum":doc["sha256"]}
                    records.append((cid, chunk, meta))
        for offset in range(0, len(records), 64):
            batch = records[offset:offset+64]
            vectors = model.encode([x[1] for x in batch], batch_size=32, normalize_embeddings=True, show_progress_bar=False).tolist()
            collection.upsert(ids=[x[0] for x in batch], documents=[x[1] for x in batch], metadatas=[x[2] for x in batch], embeddings=vectors)
        print(f"Indexed {doc['document_id']}: {len(records)} chunks")
