# Commonplace 1.0 — user guide

A local document workspace with actual hybrid retrieval, source-page citations, portable evidence and optional on-device MLX generation.

## Install and start

Requirements: Node.js 26.7+ and npm 11+, Python 3.13. Use the source ZIP from the release, or clone the repository. Open a terminal in that project directory.

```sh
node scripts/product.mjs check
node scripts/product.mjs install
node scripts/product.mjs start
```

Open **http://127.0.0.1:8792**. The installer restores the committed dependency locks and builds the original frontend/backend; it does not replace the backend with a browser simulation. First installation needs internet access. No paid provider account or runtime API key is required for the included synthetic examples. The launcher does not install or modify system-wide PostgreSQL/.NET services. Existing occupied ports are refused by the owned stack.

Use PRODUCT_PYTHON to select an installed Python 3.13 executable. The original detailed setup route remains in the root README. Supported/verified operating-system conditions are described in [VERIFICATION.md](VERIFICATION.md).

## Access

No provider key or sign-in is needed. Install uses source-quotes mode by default. Add --with-generator to both install and start for actual MLX generation on Apple Silicon.

## Complete the workflow

1. Load the synthetic documents or upload text-based PDF, Markdown or text files.
2. Choose which documents a question may use and run actual semantic + keyword retrieval.
3. Use Source quotes, or explicitly install/enable local MLX generation on Apple Silicon.
4. Open the original page/passages, retain conversation history and download JSON evidence.

## Stop, keep and recover work

Use Ctrl-C in the terminal that owns the app. Keep private .citedesk state for documents/history. Model weights are separately downloaded into .models and never included in releases. Stop the worker before copying workspace files.

Retain private state outside Git and public releases. Do not delete or replace it to fix a startup error. Read the visible error, confirm required versions and free ports, then retry. The launcher never automatically resets a working database. After a crash, follow the existing recovery semantics in the root README and architecture record.

## Release boundary

English, text-based files and one local user. No OCR, cloud synchronization or hosted service. Source quotes are extractive; generated answers can fail citation checks and be withheld. The published 15/17 model-evaluation result is not general accuracy.

This is an original self-initiated product developed with AI assistance. Public examples are synthetic. No customer deployment, paid contract, customer usage or commercial outcome is claimed.

## Evidence and handover

[14 contract checks, one native model/restart scenario and 11 Chromium workflows; the separate synthetic model evaluation retains its observed 15/17 result](VERIFICATION.md) are described with their actual conditions and limits. The public release walkthrough presents actual captures and a real local recording. It is separate from the locally installed application.

Read [release scope](RELEASE_SCOPE.md), [architecture](ARCHITECTURE.md), the root README and SECURITY.md before adapting the product to other environments. Application code and original synthetic examples use MIT; third-party packages keep their upstream licenses and notices.

## Optional actual local generation

Source-quotes mode is the default and performs actual retrieval without pretending to generate an AI answer. On Apple Silicon macOS, explicitly choose the MLX installation and start mode:

```sh
node scripts/product.mjs install --with-generator
node scripts/product.mjs start --with-generator
```

This downloads pinned model weights (approximately 1.06 GB total with embeddings) into ignored .models. No weights are included in the source release. Generated answers may be withheld when citation validation fails. The published synthetic evaluation remains 15/17; it is not a general accuracy guarantee.

## Current 1.2 release

**Commonplace 1.2.0** uses a distinct working interface: Reading workspace: selected documents, actual source quotes, optional local AI answer and original page evidence. Current captures come from the actual local application. [Paired design QA](../design-qa.md) and [implementation CI](https://github.com/SemmAlexx/commonplace/actions/runs/48828997602) record the observations; the original verification below remains historical evidence. The retained 1.0 video shows the earlier name/interface.

14 domain/contract checks and 11 browser scenarios passed on the implementation commit, plus 1 separate native integration check. English, text-based files and one local user. No OCR, cloud synchronization or hosted service. Source quotes are extractive; generated answers can fail citation checks and be withheld. The published 15/17 model-evaluation result is not general accuracy.
