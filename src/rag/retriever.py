from src.config import ROOT, MODEL, COLLECTION, MAX_DISTANCE

def retrieve(query, top_k=5, max_distance=None):
    import chromadb
    from sentence_transformers import SentenceTransformer
    client = chromadb.PersistentClient(path=str(ROOT / "data/vector_store"))
    collection = client.get_collection(COLLECTION)
    if not collection.count(): return []
    model = SentenceTransformer(MODEL, device="cpu")
    vector = model.encode([query], normalize_embeddings=True).tolist()
    result = collection.query(query_embeddings=vector, n_results=min(top_k * 3, collection.count()), include=["documents", "metadatas", "distances"])
    threshold = MAX_DISTANCE if max_distance is None else max_distance
    output = []
    for cid, text, meta, distance in zip(result["ids"][0], result["documents"][0], result["metadatas"][0], result["distances"][0]):
        if distance > threshold: continue
        words = set(text.split())
        if any(len(words & set(x["text"].split())) / max(1, min(len(words), len(set(x["text"].split())))) > .8 for x in output): continue
        output.append({"id":cid, "text":text, "metadata":meta, "distance":distance})
        if len(output) == top_k: break
    return output
