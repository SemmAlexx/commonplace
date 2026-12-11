# Verification record

Recorded **2026-12-10** on macOS / Apple Silicon with Python **3.13.7**, Node.js
**26.7.0**, FastEmbed **0.9.1**, MLX LM **0.32.2**, Playwright **1.64.1** and the
pinned model revisions in [model-provenance.json](evidence/model-provenance.json).
Actual ONNX embeddings and actual Qwen3-1.7B local inference were used in native
and browser checks. No provider API or fabricated model response was used.

## Contracts: 14 passed

Tests cover actual PDF page preservation; malformed/empty/binary/unsupported files;
safe filenames; atomic deduplication/library limits; selected-document retrieval
isolation; removal of originals, vectors, FTS and dependent chats; late completion
after cancellation; restart recovery; queue bounds; host/origin/API guards; and
streamed-body limits before JSON parsing. The default suite does not load models.

## Native models and restart: 1 passed

The integration test starts a real server with local models, loads/indexes the
three examples, generates the USD 800 answer, validates its original PDF page,
then stops/restarts the process. Answers and indexed documents remain available;
active and queued work become interrupted without replay.
[Machine-readable receipt](evidence/native-runtime.json).

## Browser workflow: 11 passed, no test retries

Real Chromium scenarios verify local generated answers, PDF citations/full-page
text, selected-source refusal, text uploads and byte deduplication, unreadable PDF
errors, history reload/export, cancellation without a late overwrite, document/
dependent-chat removal, no automatic resubmission after network failure, and
layouts at **320, 390, 768 and 1440 pixels**. Unhandled page errors and unexpected
external browser requests fail the suite. Images in `docs/images` come from this
workflow. Mobile checks are viewports, not physical devices.

TypeScript and production build passed. Hash-locked Python installation and
`pip check` passed; npm's lockfile installation and advisory checks completed.
The Starlette/httpx test adapter emits a deprecation warning, left visible.

## Model evaluation: 15 of 17 checks passed

The [published dataset](../examples/evaluation.json) contains 12 answerable English
questions, four unsupported general questions and one selected-source exclusion
case. [Full observed results](evidence/evaluation.json) retain question, scope,
answer/error, retrieved passages, scores, timings and generator identity.

- **12/12** answerable cases retrieved the expected document/page.
- **10/12** answerable cases passed the source-page and expected-answer-pattern check.
- All **5/5** unsupported/scope-exclusion cases returned insufficient evidence.
- `priority` and `viewer` were withheld with explicit citation-format errors after
  one model retry. Their retrieved evidence was retained; no answer was invented
  to make the result look successful.

The expected-answer patterns check selected facts, not every possible factual
claim. This is a small synthetic regression set, not an independent production
benchmark, general faithfulness measurement or promise of the same result on new
documents/hardware. Earlier runs exposed retrieval and citation-format weaknesses;
chunking/retrieval and citation-ID separation were revised before the recorded run.
The remaining failures are preserved and disclosed.

## Privacy, dependencies and limits

All published documents/answers are synthetic. No private project data or model
weights are included. Dated advisory results and license review are linked from
[THIRD_PARTY.md](THIRD_PARTY.md). Native model/browser execution is verified on
macOS; Linux CI checks contracts/types/build, not MLX. Windows is unsupported.
OCR, multilingual performance, authentication, public service deployment and robust
prompt-injection resistance were not qualified by this work.

## Current 1.2 release

**Commonplace 1.2.0** uses a distinct working interface: Reading workspace: selected documents, actual source quotes, optional local AI answer and original page evidence. Current captures come from the actual local application. [Paired design QA](../design-qa.md) and [implementation CI](https://github.com/SemmAlexx/commonplace/actions/runs/48828997602) record the observations; the original verification below remains historical evidence. The retained 1.0 video shows the earlier name/interface.

14 domain/contract checks and 11 browser scenarios passed on the implementation commit, plus 1 separate native integration check. English, text-based files and one local user. No OCR, cloud synchronization or hosted service. Source quotes are extractive; generated answers can fail citation checks and be withheld. The published 15/17 model-evaluation result is not general accuracy.
