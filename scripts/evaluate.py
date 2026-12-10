"""Run the published synthetic evaluation against a real, already running server."""
import argparse
import json
from pathlib import Path
import re
import time
import urllib.request


def evaluate(base, output):
    def request(path, body=None):
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(base + path, data=data, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as response:
            return json.load(response)

    documents = request("/api/documents")["documents"]
    names = {document["name"]: document["id"] for document in documents if document["status"] == "ready"}
    required = {"studio-handbook.pdf", "support-policy.md", "orbit-guide.md"}
    if not required.issubset(names):
        raise RuntimeError("Load and index the three bundled sample documents first.")
    health = request("/api/health")
    if not health["models"]["generator"]:
        raise RuntimeError("This evaluation requires actual local model generation.")
    cases = json.loads((Path(__file__).resolve().parents[1] / "examples/evaluation.json").read_text())
    rows = []
    for case in cases:
        scope = [names[name] for name in case.get("scope", sorted(required))]
        pending = request("/api/questions", {"question": case["question"], "document_ids": scope, "mode": "local"})
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            message = request("/api/conversations/" + pending["conversation_id"])["messages"][-1]
            if message["status"] not in {"queued", "answering"}:
                break
            time.sleep(0.1)
        else:
            raise RuntimeError("Evaluation answer timed out.")
        if case.get("unanswerable"):
            passed = message["status"] == "insufficient"
            retrieval_hit = None
        else:
            retrieval_hit = any(source["name"] == case["document"] and source["page"] == case["page"] for source in message["sources"])
            passed = message["status"] == "answered" and retrieval_hit and bool(re.search(case["answer_pattern"], message["answer"] or "", re.I))
        row = {"case": case, "passed": passed, "retrieval_hit": retrieval_hit, "observed": message}
        rows.append(row)
        print(case["id"], message["status"], "PASS" if passed else "FAIL", flush=True)
    result = {"scope": "17 original synthetic English cases; exact-pattern checks and source-page hits, not a general faithfulness benchmark.", "environment": health, "passed": sum(row["passed"] for row in rows), "total": len(rows), "answerable_retrieval_hits": sum(row["retrieval_hit"] is True for row in rows), "answerable_total": sum(not row["case"].get("unanswerable", False) for row in rows), "cases": rows}
    Path(output).parent.mkdir(parents=True, exist_ok=True)
    Path(output).write_text(json.dumps(result, indent=2) + "\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://127.0.0.1:8792")
    parser.add_argument("--output", default=".artifacts/evaluation.json")
    args = parser.parse_args()
    result = evaluate(args.base, args.output)
    print(f"{result['passed']}/{result['total']} checks passed; {result['answerable_retrieval_hits']}/{result['answerable_total']} expected source pages retrieved.")
