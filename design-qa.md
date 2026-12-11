# Commonplace · reading workspace design QA

final result: passed

## Paired visual review

The chosen autonomous target is `docs/design/selected-concept.png` (1487 × 1058). The current native source-quotes view is paired at the same CSS width in `comparison-final.jpg` and `comparison-focused.jpg`. Both pairs were inspected. The cream/oxblood serif reading layout, horizontal navigation, 20.5% document selection, 49.5% conversation and 30% source evidence replace the previous sidebar/chat-template composition. The workspace begins at y95, matching the reference. The composer begins at y876 versus reference y884 and remains visible while a long original source page scrolls within the evidence column.

Native review caught and corrected a P1 issue: long source text stretched the entire grid and pushed the composer below the viewport. The desktop workspace now has bounded height and independently scrollable evidence/conversation columns. The actual source quotes and retrieved passages retain the PDF's extracted headers, additional policies and original wording. They are longer than the simplified generated concept; no source text is rewritten to imitate the concept. Native product metadata, source-selection state and factual mode labels remain visible. Remaining font/icon spacing differences are P3; no P0/P1/P2 issue remains in the inspected screens.

## Actual application verification

Loaded and indexed three original synthetic documents. An actual local Qwen3 answer returned USD 800 per teammate and citation 1 to studio-handbook.pdf page 2. The original full page contained that amount. A second actual query in Source quotes mode extracted real source text without generation. Excluding the handbook and guide, leaving only support-policy.md, caused the local AI answer to be withheld for insufficient evidence. Library search filtered the real indexed documents; conversation history survived a reload and reopened the saved evidence.

All three views passed native layout checks at 320/390/768/1440 pixels (12 combinations), without document overflow. The final native console warning/error log was empty. Production build and 14 contract checks passed. The separate native MLX integration test passed: actual generation, source page, persisted answer after restart and interrupted active/queued work without replay. It ran with the existing pinned local models and Metal access. Optional MLX generation is not mocked.

## Browser release gate and file operations

The local in-app browser's file automation is unavailable. It is not recorded as a passed native upload/download. A dedicated GitHub Chromium gate exercises the default Source quotes installation against the real ONNX/FTS backend: real PDF/download bytes, selected-document scope, uploads, duplicate bytes, parse errors, library filtering, persisted conversation export, unavailable-generator UI, dependent-document deletion, refused repeated submission and four responsive widths (11 workflows). The original separate MLX browser suite remains available and requires Apple Silicon/Metal; its previous-release result is not claimed as a current Linux generator check. Publication requires the current Source quotes gate to pass.

## Public materials and rights

A separate editorial reading-notes page uses current real captures for Source quotes, the optional local AI answer and the library. Public native checks passed 320/390/768/1440: all images loaded, no document overflow, copied-command confirmation visible and no browser warning/error logs. Historical CiteDesk 1.0 video is explicitly labelled. Generated concept files are design references only. Standard Phosphor React 2.1.10 icons are MIT-licensed and recorded in the updated exact lock inventory; system fonts are not bundled. No model weights, client documents, workspace database or build output is published.

## Limits

One local English-text workspace, with explicit file/size limits. No OCR, cloud sync, hosted service or general accuracy claim. The historical 15/17 synthetic model evaluation remains unchanged and bounded to its original dataset.

The first GitHub browser attempt could not launch Chromium: Ubuntu 24.04 restricted its user-namespace sandbox. No application scenario ran. The gate uses Ubuntu 22.04, retaining chromiumSandbox: true; browser protection is not disabled.
