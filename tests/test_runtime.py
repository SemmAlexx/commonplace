import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time
import urllib.request
import pytest
from citedesk.config import ROOT


@pytest.mark.integration
def test_real_models_and_persistent_recovery(tmp_path):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    process = None
    log = (tmp_path / "server.log").open("w")

    def request(path, body=None):
        req = urllib.request.Request(base + path, data=None if body is None else json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as response:
            return json.load(response)

    def wait(predicate, timeout=40):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                result = predicate()
                if result:
                    return result
            except (OSError, ConnectionError):
                pass
            time.sleep(0.05)
        raise AssertionError("Real runtime condition timed out.")

    def start():
        nonlocal process
        env = dict(os.environ, HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1", TOKENIZERS_PARALLELISM="false")
        process = subprocess.Popen([sys.executable, "-m", "citedesk", "--generator", "--port", str(port), "--data-dir", str(tmp_path / "data"), "--model-dir", str(ROOT / ".models")], cwd=ROOT, env=env, stdout=log, stderr=log)
        return wait(lambda: (lambda value: value if value["models"]["state"] == "ready" else None)(request("/api/health")))

    def stop():
        if process and process.poll() is None:
            process.send_signal(signal.SIGINT)
            try:
                process.wait(timeout=25)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                raise AssertionError("Server did not stop cooperatively.")

    def message(value):
        return request("/api/conversations/" + value["conversation_id"])["messages"][-1]

    try:
        health = start()
        request("/api/demo", {})
        docs = wait(lambda: (lambda rows: rows if len(rows) == 3 and all(d["status"] == "ready" for d in rows) else None)(request("/api/documents")["documents"]))
        scope = [doc["id"] for doc in docs]
        pending = request("/api/questions", {"question": "What is the annual learning allowance?", "document_ids": scope, "mode": "local"})
        answer = wait(lambda: (lambda value: value if value["status"] not in {"queued", "answering"} else None)(message(pending)))
        assert answer["status"] == "answered" and "800" in answer["answer"]
        assert answer["metrics"]["generator"] == health["models"]["generator"]
        assert any(source["name"] == "studio-handbook.pdf" and source["page"] == 2 for source in answer["sources"])
        source = next(source for source in answer["sources"] if source["name"] == "studio-handbook.pdf")
        assert "USD 800" in request(f"/api/documents/{source['document_id']}/pages/2")["text"]
        active = request("/api/questions", {"question": "Explain all leave, equipment, onboarding, support and import rules in full detail, citing each one.", "document_ids": scope, "mode": "local"})
        wait(lambda: message(active)["status"] == "answering")
        queued = request("/api/questions", {"question": "What are the import rules?", "document_ids": scope, "mode": "local"})
        stop()
        start()
        assert message(pending)["answer"] == answer["answer"]
        assert message(active)["status"] == "interrupted"
        assert message(queued)["status"] == "interrupted"
        assert all(doc["status"] == "ready" for doc in request("/api/documents")["documents"])
        time.sleep(0.3)
        assert message(queued)["status"] == "interrupted"
        receipt = {"actualLocalGeneration": True, "generator": health["models"]["generator"], "embedding": health["models"]["embedding"], "correctPdfSourcePage": True, "originalPageReadable": True, "answersAndVectorsSurviveRestart": True, "activeAndQueuedWorkInterruptedWithoutReplay": True}
        if os.environ.get("CITEDESK_VERIFICATION_RECEIPT"):
            Path(os.environ["CITEDESK_VERIFICATION_RECEIPT"]).write_text(json.dumps(receipt, indent=2) + "\n")
    finally:
        stop()
        log.close()
