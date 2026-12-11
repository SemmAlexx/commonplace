# Commonplace

**Current release: [Commonplace 1.2.0](https://github.com/SemmAlexx/commonplace/releases/tag/v1.2.0).** Reading workspace: selected documents, actual source quotes, optional local AI answer and original page evidence. [Current product captures](https://semmalexx.github.io/commonplace/) · [Design checks](design-qa.md) · [Name and compatibility](docs/NAME_CHANGE.md).

The full application runs locally. Public pages contain actual captures and a clearly labelled historical 1.0 recording. English, text-based files and one local user. No OCR, cloud synchronization or hosted service. Source quotes are extractive; generated answers can fail citation checks and be withheld. The published 15/17 model-evaluation result is not general accuracy.


**Local product release 1.2** · [Watch the real product](https://semmalexx.github.io/commonplace/) · [Download release](https://github.com/SemmAlexx/commonplace/releases/tag/v1.2.0) · [User guide](docs/USER_GUIDE.md) · [Released scope](docs/RELEASE_SCOPE.md)

The public walkthrough contains actual screens and a real local recording. Install the full application on your own machine with the prerequisite check, installer and launcher in the user guide.

**Your documents. Answers with sources.** A working local knowledge workspace for
PDFs, Markdown and text, with hybrid retrieval, optional on-device language model
generation and inspectable page-level citations.

**React · TypeScript · FastAPI · SQLite FTS5 · FastEmbed / ONNX · MLX**

![Actual Commonplace workspace answering from page two of the synthetic handbook](docs/images/answer-evidence.png)

Original portfolio project by [SemmAlexx](https://github.com/SemmAlexx). All bundled
company/product documents are fictional. No client work or production deployment
is claimed. [Why this project fits current Upwork demand](docs/MARKET_FIT.md).

## A complete local workflow

1. Upload a text-based PDF, UTF-8 Markdown or text file, or load the three original
   sample documents. Real indexing state, file hashing and duplicate detection are
   shown in the library.
2. Select the documents a question may use. Commonplace combines **384-dimensional
   MiniLM semantic vectors and SQLite FTS5 keyword search** using reciprocal-rank
   fusion. Only selected documents enter retrieval.
3. Choose **Local AI answer** for actual Qwen3-1.7B MLX generation, or **Source quotes**
   for explicitly extractive source sentences without an LLM.
4. Open a citation to inspect its original passage, read the full extracted PDF
   page or download the original file. Citation identifiers are checked against the
   actual retrieved passages.
5. Keep conversation history, cancel a queued/running answer and download its JSON
   evidence. Documents, vectors and answers survive a process restart.

Unknown questions can return **Not enough evidence**. Invalid model citation output
gets one format retry, then an explicit error with the retrieved evidence retained.
Citation validation checks references, **not the factual truth of every sentence**.
Always inspect the sources.

The published synthetic evaluation recorded **15/17 checks passed**, with the
expected page retrieved for **all 12 answerable cases**. Two model responses failed
citation validation and were withheld with their passages still available. These
are bounded sample results, not a general accuracy benchmark.

## Run on Apple Silicon with actual local generation

Verified with macOS / Apple Silicon, Python **3.13.7**, Node.js **26.7.0** and npm 11.
No API keys, paid accounts or cloud model providers are required.

```bash
git clone https://github.com/SemmAlexx/commonplace.git
cd commonplace
python3.13 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r requirements-mlx.lock
.venv/bin/python -m citedesk prepare --with-generator
npm --prefix frontend ci
npm --prefix frontend run build
.venv/bin/python -m citedesk --generator
```

Open **http://127.0.0.1:8792** and choose **Try the sample workspace**. After indexing,
ask “What is the annual learning allowance?” and open the citation for **page 2**.
The USD 800 answer comes from the actual synthetic PDF, not a prepared chat response.

Model setup explicitly downloads pinned public Apache-2.0 model revisions, about
1.06 GB total. Weights are stored in ignored `.models/`, never in Git. Subsequent
inference uses those local files. Use `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1`
when serving to additionally enforce the model libraries' offline mode. Installation
and model preparation need internet access; local model calls do not use a provider API.

Runtime data is in ignored `.citedesk/`. Stop with Ctrl+C and restart the same
command to keep the workspace. One process owns each data directory; do not run
multiple Uvicorn workers. `--port`, `--data-dir` and `--model-dir` are configurable.

## Source quotes mode

For an installation without MLX, install `requirements.lock`, run
`python -m citedesk prepare` and serve without `--generator`. The same semantic/
keyword retrieval works; responses are labeled **Source quotes**, with no simulated
AI generation. MLX generation requires Apple Silicon. POSIX process locking is used;
Windows is not supported. Linux contract/build CI is separate from native macOS
model/browser verification.

## Inspect the implementation and evidence

- [Demo walkthrough and actual screenshots](docs/DEMO.md)
- [Architecture, retrieval and API](docs/ARCHITECTURE.md)
- [Recorded checks and limitations](docs/VERIFICATION.md)
- [Published 17-case evaluation set](examples/evaluation.json) and
  [actual model evaluation output](docs/evidence/evaluation.json)
- [Real exported conversation](docs/evidence/conversation.json)
- [Dependencies, licenses and model provenance](docs/THIRD_PARTY.md)

```bash
.venv/bin/python -m pytest -q
npm --prefix frontend run check
npm --prefix frontend run build
.venv/bin/python -m pytest -q -m integration
cd frontend
npx playwright install chromium
npm run test:e2e
```

The default tests do not download or load models. Integration and browser tests
require prepared models and the MLX environment. Browser tests start an isolated
workspace on port 8903. To repeat the synthetic evaluation, run the app with local
generation, load the three sample documents, then run:

```bash
.venv/bin/python scripts/evaluate.py --output .artifacts/evaluation.json
```

## Deliberate bounds

A single-user loopback application, with **25 documents, 4 MiB per file, 80 PDF
pages and 160,000 extracted characters per document**. Scanned PDFs need OCR before
upload; DOCX, website crawling and cloud drive synchronization are not implemented.
English retrieval/generation is the verified scope. Each question is retrieved
independently from selected documents; saved conversation history is not model memory.

One worker handles indexing/generation; up to three unanswered questions can queue.
Cancellation is cooperative between generated tokens/observation steps. On restart
unfinished tasks become interrupted and are not automatically replayed. Removing
a document removes its file, index entries and conversations that used it. The
history list shows the most recent 40 conversations.

No authentication, multi-tenant access control or public hosting is included.
Uploaded documents and generated text are treated as untrusted content; source
instructions are discouraged in the prompt, but robust prompt-injection resistance
or general answer accuracy is not certified by this demonstration.

## License

Original code and synthetic examples: [MIT](LICENSE). Third-party libraries and
separately downloaded model weights retain their own licenses.
