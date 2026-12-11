from contextlib import asynccontextmanager
from typing import Literal
import asyncio
import io
import json
import re
from fastapi import FastAPI, HTTPException, Request, UploadFile, File
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware
from .config import ROOT, Settings
from .documents import safe_name, extract_pages, DocumentError
from .service import Workspace
from .store import Store, Conflict

ID_PATTERN = re.compile(r"(?:doc|chat|msg)_[a-f0-9]{24}\Z")


class BodyLimit:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in {"POST", "PUT", "PATCH"}:
            return await self.app(scope, receive, send)
        chunks, size = [], 0
        while True:
            try:
                message = await asyncio.wait_for(receive(), timeout=8)
            except TimeoutError:
                return await JSONResponse({"detail": "Upload timed out."}, status_code=408)(scope, receive, send)
            if message["type"] == "http.disconnect":
                return
            part = message.get("body", b"")
            size += len(part)
            if size > 5 * 1024 * 1024:
                return await JSONResponse({"detail": "Request exceeds the local demo limit."}, status_code=413)(scope, receive, send)
            chunks.append(part)
            if not message.get("more_body", False):
                break
        sent = False

        async def replay():
            nonlocal sent
            if not sent:
                sent = True
                return {"type": "http.request", "body": b"".join(chunks), "more_body": False}
            return await receive()
        await self.app(scope, replay, send)


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=3, max_length=800)
    document_ids: list[str] = Field(min_length=1, max_length=25)
    mode: Literal["quotes", "local"] = "quotes"
    conversation_id: str | None = None


def create_app(settings=None):
    settings = settings or Settings()
    store = Store(settings.data_dir)
    workspace = Workspace(settings, store)

    @asynccontextmanager
    async def lifespan(app):
        workspace.start()
        yield
        workspace.stop()

    app = FastAPI(title="Commonplace", version="1.2.0", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url="/api/openapi.json")
    app.state.store, app.state.workspace = store, workspace
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
    app.add_middleware(BodyLimit)

    @app.middleware("http")
    async def boundaries(request: Request, call_next):
        if request.method in {"POST", "PUT", "DELETE", "PATCH"}:
            origin = request.headers.get("origin")
            if origin and origin not in {settings.origin, settings.origin.replace("127.0.0.1", "localhost")}:
                return JSONResponse({"detail": "Only this local workspace may submit changes."}, status_code=403)
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, error):
        return JSONResponse({"detail": "Request validation failed. Check the question, source selection and mode."}, status_code=422)

    def ready():
        if workspace.state != "ready":
            raise HTTPException(503, workspace.error or "Local models are loading. Please wait.")

    def document_or_404(document_id):
        if not ID_PATTERN.fullmatch(document_id):
            raise HTTPException(404, "Document not found.")
        document = store.document(document_id)
        if not document:
            raise HTTPException(404, "Document not found.")
        return document

    def add_document(name, data):
        name = safe_name(name)
        if name.rsplit(".", 1)[-1].lower() not in {"pdf", "md", "txt"}:
            raise HTTPException(415, "Choose a PDF, Markdown or plain text file.")
        if not data or len(data) > settings.max_file_bytes:
            raise HTTPException(413, "Choose a nonempty file no larger than 4 MiB.")
        try:
            document, duplicate = store.add_document(name, data, settings.max_documents)
        except Conflict as error:
            raise HTTPException(409, str(error)) from None
        if not duplicate:
            workspace.enqueue("document", document["id"])
        return {"document": document, "duplicate": duplicate}

    @app.get("/api/health")
    def health():
        return {"status": "ok", "version": "1.2.0", "mode": "single-user-local", "models": workspace.status()}

    @app.get("/api/documents")
    def documents():
        return {"documents": store.documents()}

    @app.post("/api/documents", status_code=202)
    async def upload(file: UploadFile = File(...)):
        ready()
        try:
            data = await file.read(settings.max_file_bytes + 1)
            return add_document(file.filename, data)
        finally:
            await file.close()

    @app.post("/api/demo", status_code=202)
    def load_demo():
        ready()
        names = ["studio-handbook.pdf", "support-policy.md", "orbit-guide.md"]
        return {"loaded": [add_document(name, (ROOT / "examples" / name).read_bytes()) for name in names]}

    @app.get("/api/documents/{document_id}/pages/{page_number}")
    def source_page(document_id: str, page_number: int):
        document = document_or_404(document_id)
        if document["status"] != "ready" or not 1 <= page_number <= settings.max_pages:
            raise HTTPException(404, "Indexed page not found.")
        try:
            pages = extract_pages((settings.data_dir / "uploads" / document_id).read_bytes(), document["name"], settings)
        except DocumentError:
            raise HTTPException(422, "The original source could not be read.") from None
        text = next((body for number, body in pages if number == page_number), None)
        if text is None:
            raise HTTPException(404, "Readable source page not found.")
        return {"document_id": document_id, "name": document["name"], "page": page_number, "text": text}

    @app.get("/api/documents/{document_id}/download")
    def download(document_id: str):
        document = document_or_404(document_id)
        return FileResponse(settings.data_dir / "uploads" / document_id, media_type="application/octet-stream", filename=document["name"])

    @app.delete("/api/documents/{document_id}")
    def remove_document(document_id: str):
        document_or_404(document_id)
        return {"removed_conversations": store.delete_document(document_id)}

    @app.get("/api/conversations")
    def conversations():
        return {"conversations": store.conversations()}

    @app.get("/api/conversations/{conversation_id}")
    def conversation(conversation_id: str):
        value = store.conversation(conversation_id)
        if not value:
            raise HTTPException(404, "Conversation not found.")
        return value

    @app.delete("/api/conversations/{conversation_id}")
    def remove_conversation(conversation_id: str):
        store.delete_conversation(conversation_id)
        return {"removed": True}

    @app.post("/api/questions", status_code=202)
    def question(body: Question):
        ready()
        if len(body.question.strip()) < 3:
            raise HTTPException(422, "Write a question with at least three non-padding characters.")
        if body.mode == "local" and not workspace.generator:
            raise HTTPException(409, "The local generator is not enabled. Choose Source quotes mode.")
        if len(set(body.document_ids)) != len(body.document_ids):
            raise HTTPException(422, "Select each document only once.")
        try:
            message = store.enqueue_question(body.question.strip(), body.document_ids, body.mode, body.conversation_id)
        except Conflict as error:
            raise HTTPException(409, str(error)) from None
        workspace.enqueue("message", message["id"])
        return message

    @app.post("/api/messages/{message_id}/cancel")
    def cancel(message_id: str):
        if not store.message(message_id):
            raise HTTPException(404, "Question not found.")
        store.cancel(message_id)
        return store.message(message_id)

    @app.get("/api/conversations/{conversation_id}/export")
    def export(conversation_id: str):
        value = store.conversation(conversation_id)
        if not value:
            raise HTTPException(404, "Conversation not found.")
        return Response(json.dumps({"application": "Commonplace 1.2.0", "scope": "Local document observations; citation presence is not a factual accuracy guarantee.", "conversation": value}, indent=2), media_type="application/json", headers={"Content-Disposition": 'attachment; filename="commonplace-conversation.json"'})

    built = ROOT / "frontend" / "dist"
    if (built / "assets").exists():
        app.mount("/assets", StaticFiles(directory=built / "assets"), name="assets")

    @app.get("/", response_class=HTMLResponse)
    def home():
        if not (built / "index.html").is_file():
            return HTMLResponse("Build the frontend with npm --prefix frontend ci and npm --prefix frontend run build.", status_code=503)
        return HTMLResponse((built / "index.html").read_text())

    return app
