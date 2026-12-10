# A real document workflow

The images below are browser captures of the working application. Documents and
companies are synthetic; answers are produced by actual local model inference.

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

![Actual empty CiteDesk workspace](images/empty-workspace.png)

## Answer and page evidence

![Actual local Qwen3 answer, retrieved PDF passage and original page text](images/answer-evidence.png)

## Library and explicit parse errors

This capture includes a synthetic text upload and a deliberately unreadable PDF,
showing duplicate handling and a real parse-error state. No failing upload is
presented as an indexed source.

![Actual document library after successful and deliberately invalid uploads](images/library.png)

## Mobile workspace

Chromium at 390 pixels; this is viewport emulation, not a physical-device test.

<img src="images/mobile.png" width="390" alt="Actual CiteDesk responsive source workspace at 390 pixels">

See the [real exported conversation](evidence/conversation.json) and
[full synthetic evaluation](evidence/evaluation.json) for the underlying observations.
