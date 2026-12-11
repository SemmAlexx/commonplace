import fcntl
import logging
import queue
import threading
import time
from .config import EMBEDDING, GENERATOR
from .documents import extract_pages, chunk_pages, DocumentError
from .generation import Cancelled, GenerationError, LocalGenerator
from .retrieval import Embedder, retrieve, evidence_answer

log = logging.getLogger(__name__)


class Workspace:
    def __init__(self, settings, store):
        self.settings, self.store = settings, store
        self.queue = queue.Queue()
        self.stopping = threading.Event()
        self.thread = threading.Thread(target=self.loop, name="citedesk-model-worker", daemon=True)
        self.embedder = self.generator = self.lockfile = None
        self.state = "starting"
        self.error = None

    def start(self):
        self.lockfile = (self.settings.data_dir / ".instance.lock").open("a")
        try:
            fcntl.flock(self.lockfile, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            self.lockfile.close()
            raise RuntimeError("Another Commonplace process already owns this workspace.") from None
        self.store.recover()
        self.thread.start()

    def stop(self):
        self.stopping.set()
        self.thread.join(timeout=20)
        if not self.thread.is_alive():
            self.lockfile.close()

    def enqueue(self, kind, item_id):
        self.queue.put((kind, item_id))

    def status(self):
        return {"state": self.state, "error": self.error, "embedding": EMBEDDING, "generator": GENERATOR if self.settings.generator else None, "modes": ["quotes", "local"] if self.generator else ["quotes"], "pending_jobs": self.queue.qsize()}

    def check_cancel(self, message_id):
        message = self.store.message(message_id)
        if self.stopping.is_set() or not message or message["status"] == "cancelled":
            raise Cancelled()

    def index(self, document_id):
        document = self.store.document(document_id)
        if not document:
            return
        self.store.set_document_status(document_id, "indexing")
        data = (self.settings.data_dir / "uploads" / document_id).read_bytes()
        pages = extract_pages(data, document["name"], self.settings)
        chunks = chunk_pages(pages)
        vectors = self.embedder.embed([chunk["text"] for chunk in chunks])
        self.store.indexed(document_id, pages, chunks, [vector.tobytes() for vector in vectors])

    def answer(self, message_id):
        if not self.store.start_message(message_id):
            return
        started = time.monotonic()
        message = self.store.message(message_id)
        sources = retrieve(self.store, self.embedder, message["question"], message["scope"])
        self.check_cancel(message_id)
        answer = None
        if sources:
            if message["mode"] == "local":
                if not self.generator:
                    raise GenerationError("Local generation is not enabled on this server.")
                try:
                    answer = self.generator.answer(message["question"], sources, lambda: self.check_cancel(message_id))
                except GenerationError as error:
                    self.check_cancel(message_id)
                    self.store.finish(message_id, "error", sources=sources, error=str(error), metrics={"elapsed_ms": round((time.monotonic() - started) * 1000), "retrieved_chunks": len(sources), "embedding": EMBEDDING, "generator": GENERATOR})
                    return
            else:
                answer = evidence_answer(message["question"], sources)
        self.check_cancel(message_id)
        status = "answered" if answer else "insufficient"
        if not answer:
            answer = "I couldn't find enough evidence in the selected documents to answer this question. Try another question or add a source that covers it."
        # One transaction cannot resurrect a cancelled/deleted request.
        with self.store.connect() as db:
            import json
            metrics = {"elapsed_ms": round((time.monotonic() - started) * 1000), "retrieved_chunks": len(sources), "embedding": EMBEDDING, "generator": GENERATOR if message["mode"] == "local" else None, "generation_attempts": self.generator.last_attempts if message["mode"] == "local" and sources else 0}
            db.execute("UPDATE messages SET status=?,answer=?,sources=?,metrics=? WHERE id=? AND status='answering'", (status, answer, json.dumps(sources), json.dumps(metrics), message_id))

    def loop(self):
        try:
            self.embedder = Embedder(self.settings.model_dir)
            if self.settings.generator:
                self.generator = LocalGenerator(self.settings.model_dir)
            self.state = "ready"
        except Exception:
            log.exception("Local model initialization failed")
            self.state = "unavailable"
            self.error = "Local model files could not be loaded. Check setup instructions and the local server log."
            return
        while not self.stopping.is_set():
            try:
                kind, item_id = self.queue.get(timeout=0.1)
            except queue.Empty:
                continue
            try:
                if kind == "document":
                    self.index(item_id)
                else:
                    self.answer(item_id)
            except Cancelled:
                message = self.store.message(item_id)
                if message and message["status"] != "cancelled":
                    self.store.finish(item_id, "interrupted", error="Server stopped. This question was not replayed.")
            except Exception as error:
                log.exception("Workspace task failed")
                safe = str(error) if isinstance(error, (DocumentError, GenerationError)) else "The local task could not finish. Inspect the server log."
                if kind == "document":
                    self.store.set_document_status(item_id, "error", safe)
                else:
                    message = self.store.message(item_id)
                    if message and message["status"] == "answering":
                        self.store.finish(item_id, "error", error=safe)
            finally:
                self.queue.task_done()
