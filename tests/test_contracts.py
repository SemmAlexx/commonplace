from pathlib import Path
import json
import numpy as np
import pytest
from fastapi.testclient import TestClient
from citedesk.app import create_app
from citedesk.config import Settings, ROOT
from citedesk.documents import DocumentError, extract_pages, chunk_pages, safe_name
from citedesk.store import Store, Conflict
from citedesk.retrieval import retrieve, evidence_answer


def test_real_pdf_preserves_source_pages():
    pages = extract_pages((ROOT / "examples/studio-handbook.pdf").read_bytes(), "handbook.pdf", Settings())
    assert len(pages) == 3
    assert "USD 800" in pages[1][1] and "Vacation" in pages[2][1]
    assert {chunk["page"] for chunk in chunk_pages(pages)} == {1, 2, 3}


@pytest.mark.parametrize("data,name", [(b"not a PDF", "a.pdf"), (b"", "a.txt"), (b"\xff", "a.md"), (b"a\x00b", "a.txt"), (b"hello", "a.exe")])
def test_unreadable_uploads_are_explicit_errors(data, name):
    with pytest.raises(DocumentError):
        extract_pages(data, name, Settings())


def test_name_is_not_a_path_or_html():
    assert safe_name("../../a.pdf") == "a.pdf"
    assert safe_name("..\\..\\<script>.txt") == "_script_.txt"


def indexed(store, name, text, vector):
    document, duplicate = store.add_document(name, text.encode(), 25)
    store.indexed(document["id"], [(1, text)], [{"page": 1, "text": text}], [np.asarray(vector, dtype=np.float32).tobytes()])
    return document["id"]


def test_deduplication_and_library_limit_are_atomic(tmp_path):
    store = Store(tmp_path)
    first, duplicate = store.add_document("a.txt", b"same", 1)
    second, duplicate = store.add_document("renamed.txt", b"same", 1)
    assert duplicate and first["id"] == second["id"] and len(store.documents()) == 1
    with pytest.raises(Conflict):
        store.add_document("b.txt", b"different", 1)


def test_retrieval_never_crosses_selected_document_scope(tmp_path):
    store = Store(tmp_path)
    one = indexed(store, "public.txt", "The public equipment cycle is 36 months.", [1, 0])
    two = indexed(store, "other.txt", "The private equipment cycle is 99 months.", [1, 0])
    class Embed:
        def embed(self, texts):
            return np.array([[1, 0]], dtype=np.float32)
    result = retrieve(store, Embed(), "equipment cycle", [one])
    assert len(result) == 1 and result[0]["document_id"] == one
    assert "99" not in evidence_answer("equipment cycle", result)
    assert store.chunks([two])


def test_document_removal_purges_vectors_original_and_referencing_chats(tmp_path):
    store = Store(tmp_path)
    one = indexed(store, "a.txt", "Alpha policy covers the equipment cycle.", [1, 0])
    two = indexed(store, "b.txt", "Beta support policy is independent.", [0, 1])
    first = store.enqueue_question("Alpha policy?", [one], "quotes")
    second = store.enqueue_question("Beta policy?", [two], "quotes")
    removed = store.delete_document(one)
    assert first["conversation_id"] in removed and not store.message(first["id"])
    assert store.message(second["id"]) and not (tmp_path / "uploads" / one).exists()
    assert store.chunks([one]) == []
    with store.connect() as db:
        assert not db.execute("SELECT 1 FROM chunk_search WHERE chunk_search MATCH 'Alpha'").fetchone()


def test_cancelled_work_and_restart_are_not_silently_replayed(tmp_path):
    store = Store(tmp_path)
    document = indexed(store, "a.txt", "The equipment policy covers public devices.", [1, 0])
    cancelled = store.enqueue_question("Equipment?", [document], "quotes")
    store.cancel(cancelled["id"])
    store.finish(cancelled["id"], "answered", answer="Late worker result")
    assert store.message(cancelled["id"])["status"] == "cancelled"
    assert not store.start_message(cancelled["id"])
    active = store.enqueue_question("Policy?", [document], "quotes")
    assert store.start_message(active["id"])
    store.recover()
    reopened = Store(tmp_path)
    assert reopened.message(active["id"])["status"] == "interrupted"
    assert reopened.message(cancelled["id"])["status"] == "cancelled"


def test_answer_queue_limit_and_stale_scope(tmp_path):
    store = Store(tmp_path)
    document = indexed(store, "a.txt", "A valid public document for testing.", [1, 0])
    for i in range(3):
        store.enqueue_question("Question " + str(i), [document], "quotes")
    with pytest.raises(Conflict):
        store.enqueue_question("One too many", [document], "quotes")


def test_api_guards_upload_scope_and_origin_without_models(tmp_path):
    app = create_app(Settings(data_dir=tmp_path))
    app.state.workspace.state = "ready"
    client = TestClient(app, base_url="http://127.0.0.1:8792")
    assert client.post("/api/demo", headers={"origin": "https://outside.test"}).status_code == 403
    assert client.get("/api/health", headers={"host": "outside.test"}).status_code == 400
    assert client.post("/api/documents", files={"file": ("a.exe", b"anything")}).status_code == 415
    upload = client.post("/api/documents", files={"file": ("../../a.txt", b"Public test document")})
    assert upload.status_code == 202 and upload.json()["document"]["name"] == "a.txt"
    assert client.post("/api/questions", json={"question": "Something?", "document_ids": [upload.json()["document"]["id"]]}).status_code == 409
    assert client.post("/api/questions", json={"question": "A question?", "document_ids": ["bad"], "mode": "local"}).status_code == 409
    assert client.get("/api/documents/doc_" + "0" * 24 + "/download").status_code == 404
    assert client.post("/api/questions", json={"question": "private should not echo", "document_ids": [], "extra": "do-not-reflect"}).status_code == 422
    assert "do-not-reflect" not in client.post("/api/questions", json={"extra": "do-not-reflect"}).text


def test_request_stream_limit_applies_before_json_parsing(tmp_path):
    client = TestClient(create_app(Settings(data_dir=tmp_path)), base_url="http://127.0.0.1:8792")
    response = client.post("/api/questions", content=iter([b"a" * (1024 * 1024)] * 6), headers={"content-type": "application/json"})
    assert response.status_code == 413
