# Architecture

```mermaid
flowchart LR
  U[React workspace] --> A[FastAPI / loopback]
  A --> Q[Single model worker]
  Q --> P[PDF / Markdown / text extraction]
  P --> C[Page-preserving chunks]
  C --> E[MiniLM / ONNX embeddings]
  E --> S[(SQLite vectors + FTS5)]
  S --> R[Scoped dense + keyword retrieval]
  R --> G[Qwen3 / MLX or explicit source quotes]
  G --> V[Citation identifier validation]
  V --> H[(Conversation + evidence history)]
  H --> U
```

`documents.py` bounds supported parsing and preserves PDF page numbers. Chunks have
a 500-character target and 70-character overlap, staying within their original
page. MiniLM embeddings are normalized float32 vectors; SQLite stores their raw
bytes, with no pickle deserialization. For this bounded 25-document workspace,
NumPy computes exact cosine similarity over selected rows; there is no claim of
a distributed vector database.

FTS5 matches sanitized Unicode keyword tokens, and dense/keyword ranks are fused
with reciprocal-rank fusion (k=60). Candidates need cosine ≥0.36, or ≥0.25 with an
FTS match. At most four passages reach generation. These thresholds are demo
heuristics, not calibrated confidence scores or a general missing-answer detector.

The model prompt treats retrieved text as data. Qwen3 generates up to 220 tokens
with deterministic sampling and thinking disabled. Unsupported responses may return
`INSUFFICIENT_EVIDENCE`. Citation numbers must be nonempty and refer only to actual
retrieved passages. One model retry is allowed for invalid citation formatting;
failure retains evidence and displays an error, without pretending an answer
exists. This validates references, not factual entailment or injection immunity.

The alternative quotes mode extracts actual related sentences and labels them as
source quotes. It does not call an LLM or pretend those quotes are generated prose.
Each turn is an independent retrieval query; previous chat text is saved for the
reader and is not inserted into model context.

## Persistence and cancellation

SQLite stores document hashes/status, chunks/vectors, conversations, selected
document scopes and answer/evidence snapshots. Original uploads use generated
identifiers as filenames in a private data directory. A POSIX file lock prevents
two servers owning the same workspace. A single worker owns model inference.

Questions move from `queued` to `answering`, then `answered`, `insufficient`,
`cancelled`, `interrupted` or `error`. A cancelled/deleted request cannot be
resurrected by a late worker write. Restart marks unfinished work interrupted;
incomplete documents need removal/re-upload, with no automatic replay. Removing a
document purges its original/index entries and all conversations whose question
scope included it, so retained answer snapshots do not silently preserve that source.
This is logical deletion, not a forensic secure-erasure guarantee for SQLite pages.

## API

| Route | Purpose |
| --- | --- |
| `GET /api/health` | Actual model readiness, available modes and queue depth |
| `GET/POST /api/documents` | List or upload one supported file |
| `POST /api/demo` | Idempotently add the three bundled synthetic documents |
| `GET /api/documents/{id}/pages/{page}` | Original extracted source-page text |
| `GET /api/documents/{id}/download` | Original file as an attachment |
| `DELETE /api/documents/{id}` | Purge document and dependent conversations |
| `GET /api/conversations` | Recent 40 conversations |
| `GET/DELETE /api/conversations/{id}` | Read or remove a conversation |
| `GET /api/conversations/{id}/export` | JSON with real answers, scope, passages and metrics |
| `POST /api/questions` | Enqueue `{question, document_ids, mode, conversation_id?}` |
| `POST /api/messages/{id}/cancel` | Cancel queued/running work |
| `GET /api/openapi.json` | API contract |

## Boundaries

The CLI binds to 127.0.0.1. Host/origin checks, a streamed 5 MiB body cap, file-type/
size limits, generated identifiers, parameterized SQL and escaped React text
support the local workflow. Download endpoints send attachments with `nosniff`.
No model-generated HTML or Markdown HTML is executed. Parsing runs locally in the
worker, not an isolated hostile-file processing service. No authentication,
workspace tenants or external tool execution is present.
