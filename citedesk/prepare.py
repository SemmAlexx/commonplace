"""Explicit public-model download, with pinned revisions and no authentication."""
import hashlib
import json
from pathlib import Path
from .config import GENERATOR, GENERATOR_REVISION

EMBEDDING_REPO = "Qdrant/all-MiniLM-L6-v2-onnx"
EMBEDDING_REVISION = "d13954661f83248295ba75c1ed411eef3b7b936e"


def prepare(directory, with_generator=False):
    from huggingface_hub import snapshot_download
    directory = Path(directory).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    models = [("embedding", EMBEDDING_REPO, EMBEDDING_REVISION, ["*.json", "*.onnx", "*.txt", "README.md"])]
    if with_generator:
        models.append(("generator", GENERATOR, GENERATOR_REVISION, ["*.json", "*.safetensors", "*.txt", "README.md"]))
    receipts = []
    for name, repository, revision, patterns in models:
        path = directory / name
        snapshot_download(repo_id=repository, revision=revision, local_dir=path, allow_patterns=patterns, token=False, max_workers=2)
        files = []
        for file in sorted(path.iterdir()):
            if file.is_file():
                with file.open("rb") as stream:
                    digest = hashlib.file_digest(stream, "sha256").hexdigest()
                files.append({"name": file.name, "bytes": file.stat().st_size, "sha256": digest})
        receipts.append({"directory": name, "repository": repository, "revision": revision, "license": "Apache-2.0", "files": files})
    receipt = directory / "provenance.json"
    previous = json.loads(receipt.read_text()) if receipt.exists() else []
    by_name = {item["directory"]: item for item in previous}
    by_name.update({item["directory"]: item for item in receipts})
    receipt.write_text(json.dumps(list(by_name.values()), indent=2) + "\n")
    print("Local model files prepared. No model weights belong in the Git repository.")
