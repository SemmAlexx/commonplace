# A real document workflow

The images below are browser captures of the working application. Documents and
companies are synthetic. Source quotes are extracted from actual document text; optional AI answers use actual local model inference.

1. Start with an empty workspace. Choose **Try the sample workspace** or upload
   your own supported file. The library shows actual queue/indexing status.
2. Select the three indexed documents and **Local AI answer**. Ask “What is the
   annual learning allowance?” The model should find **USD 800** on page 2 of the
   original synthetic PDF.
3. Open citation **1**, then **Read full source page**. Compare the answer to
   the original extracted text. Download the original document if needed.
4. Select only `support-policy.md` and ask the same question. The model cannot use
   the excluded handbook; this scoped case is in the published evaluation.
5. Switch to **Source quotes** for explicitly extracted sentences without generation.
6. Open **Conversations**, reload, inspect a saved answer and export its actual JSON.
7. Stop an answer or remove a document. Document removal also removes conversations
   that used it, rather than leaving copied source text in answer snapshots.

## Workspace before adding documents

![Actual empty Commonplace workspace](images/empty-workspace.png)

## Answer and page evidence

![Actual source quotes and retrieved PDF passage](images/answer-evidence.png)

The original full page remains available in the scrollable evidence column. Optional on-device generation is captured separately:

![Actual local Qwen3 answer and PDF evidence](images/local-answer.png)

## Library and explicit parse errors

The current capture filters the three indexed synthetic documents to the handbook. The automated browser gate separately exercises real text uploads, byte deduplication and an unreadable PDF error.

![Actual document library filtered to the handbook](images/library.png)

## Mobile workspace

Chromium at 390 pixels; this is viewport emulation, not a physical-device test.

<img src="images/mobile.png" width="390" alt="Actual Commonplace responsive source workspace at 390 pixels">

See the [real exported conversation](evidence/conversation.json) and
[full synthetic evaluation](evidence/evaluation.json) for the underlying observations.
