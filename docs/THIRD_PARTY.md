# Dependencies, models and rights

Review date: **2026-12-10**. The original application, synthetic documents and application captures were created for this project and are MIT-licensed. The current interface uses Phosphor React 2.1.10 icons (MIT). Its system serif fonts are not bundled. A generated image under docs/design is a labelled visual design reference, never an application capture. No private project code or client documents were
copied. There are no stock photographs, externally loaded fonts or vendored model
weights in the repository. The PDF fixture uses a standard PDF core font without
embedding a font asset; its original source builder is included.

## Python and frontend

[Python inventory](python-dependencies.json) records the 57 installed, exactly
locked core/verification/MLX distributions and their license metadata. The core
lock excludes MLX; Apple Silicon generation uses `requirements-mlx.lock`.
Both locks include hashes. [Frontend inventory](frontend-dependencies.json) records
all package-lock entries including dev and optional platform packages.

Licenses include MIT, BSD variants, Apache-2.0, ISC, PSF-2.0, MPL-2.0 and the
combinations recorded in the inventory. Some packages carry additional notices,
including CNRI-Python, MIT-CMU, 0BSD, Zlib and CC0-1.0. These obligations remain
applicable; the root MIT license does not relicense dependencies. Packages are
installed separately, with their original license/notice files retained.

`py-rust-stemmers` had an empty metadata license field. Its installed wheel
`licenses/LICENSE` explicitly states MIT; that evidence and its SHA-256 are recorded
in the inventory. No unknown-license package was silently assigned a license.
`certifi` and optional frontend `fsevents` include MPL-2.0 terms; this application
does not modify their source. An assembled dependency/browser redistribution would
need its own notices review.

## Separately downloaded models

| Purpose | Source | License |
| --- | --- | --- |
| 384-dimensional English embeddings | [Qdrant/all-MiniLM-L6-v2-onnx](https://huggingface.co/Qdrant/all-MiniLM-L6-v2-onnx), based on sentence-transformers MiniLM | Apache-2.0 |
| On-device generation | [mlx-community/Qwen3-1.7B-4bit](https://huggingface.co/mlx-community/Qwen3-1.7B-4bit), quantized from Qwen3-1.7B | Apache-2.0 |

`prepare` pins both model revisions, disables authenticated downloads, and writes
a [provenance receipt](evidence/model-provenance.json) with exact revision/file
hashes. Inference loads only local model files and does not enable remote Python
model code. Model weights and Hugging Face caches are excluded from Git. Model
licenses and source model terms remain separate from this application's MIT license.
Playwright's Chromium is installed separately and is also excluded.

## Advisory checks

[`pip-audit`](evidence/python-audit.json) returned **zero known vulnerabilities** for
the 57-distribution MLX lock. [`npm audit`](evidence/frontend-audit.json) returned
**zero advisories** for the frontend lock. These are dated database checks, not
claims that no vulnerability can exist or appear later.

This is a dependency/license metadata review, not a legal opinion or a model
behavior/safety certification.

## Current 1.2 presentation

Current product screenshots are actual captures of original synthetic local workflows. Generated images under docs/design are labelled visual targets and are not product screenshots or browser evidence. System fonts are not redistributed. The only added locked package relative to the previous main release is Phosphor React 2.1.10 (MIT); other package versions remain unchanged. Original dependency licenses and notices remain applicable.
