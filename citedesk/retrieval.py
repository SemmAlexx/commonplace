import re
import numpy as np
from .config import EMBEDDING

STOP_WORDS = set("a an the is are was were be to of for in on at and or it its how what when who which does do can i we our my me please tell about according document documents".split())


def keywords(text):
    return [word for word in re.findall(r"[^\W_]+", text.lower(), re.UNICODE) if len(word) > 1 and word not in STOP_WORDS][:40]


class Embedder:
    def __init__(self, model_dir):
        import onnxruntime
        onnxruntime.disable_telemetry_events()
        from fastembed import TextEmbedding
        path = model_dir / "embedding"
        if not (path / "model.onnx").is_file():
            raise RuntimeError("Embedding files are missing. Run python -m citedesk prepare first.")
        self.model = TextEmbedding(EMBEDDING, specific_model_path=str(path), local_files_only=True, threads=2, providers=["CPUExecutionProvider"])

    def embed(self, texts):
        rows = np.asarray(list(self.model.embed(texts, batch_size=16)), dtype=np.float32)
        norms = np.linalg.norm(rows, axis=1, keepdims=True)
        return rows / np.maximum(norms, 1e-12)


def retrieve(store, embedder, question, scope, limit=4):
    rows = store.chunks(scope)
    if not rows:
        return []
    query = embedder.embed([question])[0]
    matrix = np.vstack([np.frombuffer(row["vector"], dtype=np.float32) for row in rows])
    similarities = matrix @ query
    dense_order = np.argsort(-similarities)
    terms = keywords(question)
    expression = " OR ".join('"' + word.replace('"', '""') + '"' for word in terms)
    lexical = store.lexical(expression, scope) if expression else []
    lexical_ranks = {chunk_id: rank for rank, chunk_id in enumerate(lexical, 1)}
    scored = []
    for rank, index in enumerate(dense_order, 1):
        row = rows[int(index)]
        similarity = float(similarities[index])
        # Bounded English demo threshold; this is not a calibrated probability.
        if similarity < 0.25 or (similarity < 0.36 and row["id"] not in lexical_ranks):
            continue
        rrf = 1 / (60 + rank)
        if row["id"] in lexical_ranks:
            rrf += 1 / (60 + lexical_ranks[row["id"]])
        scored.append((rrf, similarity, row))
    scored.sort(key=lambda item: (-item[0], -item[1], item[2]["id"]))
    return [{"citation": index, "chunk_id": row["id"], "document_id": row["document_id"], "name": row["name"], "page": row["page"], "text": row["text"], "cosine": round(similarity, 4), "retrieval_score": round(rrf, 6)} for index, (_, similarity, row) in enumerate(scored[:limit], 1)]


def evidence_answer(question, sources):
    """Explicit extractive mode: return actual source sentences, never simulated AI."""
    terms = set(keywords(question))
    sentences = []
    for source in sources:
        for sentence in re.split(r"(?<=[.!?])\s+|\n\s*\n", source["text"]):
            sentence = " ".join(sentence.split())
            if len(sentence) > 30 and not sentence.startswith("#"):
                score = len(terms.intersection(keywords(sentence)))
                if score:
                    sentences.append((score, source["cosine"], sentence, source["citation"]))
    sentences.sort(key=lambda item: (-item[0], -item[1]))
    if not sentences:
        return None
    selected = []
    seen = set()
    for _, _, sentence, citation in sentences:
        if sentence not in seen:
            selected.append(f"“{sentence}” [{citation}]")
            seen.add(sentence)
        if len(selected) == 2:
            break
    return "\n\n".join(selected)
