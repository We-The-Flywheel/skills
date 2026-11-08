#!/usr/bin/env python3
"""Offline tests for council.py against a fake OpenAI-compatible gateway.

Run: python3 -m unittest discover -s tests -v   (from the multi-llm dir)
No network or API key needed: a local HTTP server plays the gateway and
answers per-model from a mutable scenario dict.
"""
import importlib.util
import io
import json
import os
import sys
import tempfile
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

COUNCIL_PATH = Path(__file__).resolve().parent.parent / "council.py"

BUDGET_BODY = {"error": {"message": "API key budget limit exceeded (daily limit). "
                                   "Contact your org admin. $0.36 of $0.25 used; "
                                   "resets 2026-11-09T00:00:00.000Z.", "code": 403}}
ENDPOINT_BODY = {"error": {"message": "0 endpoints out of 2 requested are available "
                                      "matching your guardrail restrictions and data policy."}}

# scenario: model_id -> ("ok",) | (http_status, body_dict) | ("rank_garbage",)
SCENARIO: dict = {}
CALLS: list = []  # {"model", "max_tokens", "stage1": bool}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        req = json.loads(self.rfile.read(length) or b"{}")
        model = req.get("model", "")
        messages = req.get("messages", [])
        text = messages[0]["content"] if messages else ""
        CALLS.append({"model": model, "max_tokens": req.get("max_tokens"),
                      "stage1": text == QUESTION, "temperature": req.get("temperature"),
                      "stage": "preflight" if req.get("max_tokens") == 1 else "rank" if "Rank these responses" in text else "synthesize" if "synthesizing multiple AI perspectives" in text else "diverge"})
        if "synthesizing multiple AI perspectives" in text and SCENARIO.get("__hold_synth__"):
            entered, release = SCENARIO["__hold_synth__"]
            entered.set()
            if not release.wait(10):
                return self._error(500, {"error": {"message": "fixture wait expired"}})
        action = SCENARIO.get(model, ("ok",))
        if action[0] == "raw_json":
            raw = action[1].encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return
        if SCENARIO.get("__fail_synth__") and "synthesizing multiple AI perspectives" in text:
            return self._error(SCENARIO.get("__fail_synth_status__", 500), {"error": {"message": "boom"}})
        if action[0] == "answer_error" and text == QUESTION:
            return self._error(404, ENDPOINT_BODY)
        if action[0] == "answer_error":
            action = ("ok",)
        if action[0] == "rank_invalid" and "Rank these responses" in text:
            return self._reply(200, json.dumps(action[1]), model)
        if action[0] == "rank_invalid":
            action = ("ok",)
        if action[0] == "rank_garbage" or (action[0] == "ok" and "Rank these responses" in text):
            content = "no json here" if action[0] == "rank_garbage" else json.dumps([chr(65+i) for i in range(text.count('--- Response '))])
            return self._reply(200, content, model)
        if action[0] == "ok":
            content = "CONSENSUS" if model == council.SYNTHESIZER else f"answer from {model}"
            return self._reply(200, content, model)
        status, body = action
        raw = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _error(self, status, body):
        raw = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _reply(self, status, content, model):
        raw = json.dumps({"choices": [{"message": {"content": content}}],
                          "usage": {"prompt_tokens": 10, "completion_tokens": 5},
                          "model": model}).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


QUESTION = "Should we use Redis or Memcached?"
council = None  # imported in setUpModule once the fake gateway is up


def setUpModule():
    global council
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    os.environ["AI_GATEWAY_OPENROUTER_URL"] = f"http://127.0.0.1:{server.server_port}/v1"
    os.environ["MULTILLM_GATEWAY_TOKEN"] = "test-token"
    spec = importlib.util.spec_from_file_location("council", COUNCIL_PATH)
    council = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(council)
    council.RETRY_DELAYS = []  # no real backoff in tests


def run_main(argv):
    out, err = io.StringIO(), io.StringIO()
    code = 0
    with redirect_stdout(out), redirect_stderr(err):
        try:
            council.main.__wrapped__ if False else None
            old = sys.argv
            sys.argv = ["council.py"] + argv
            try:
                council.main()
            except SystemExit as e:
                code = e.code or 0
            finally:
                sys.argv = old
        except Exception:
            raise
    return code, out.getvalue(), err.getvalue()


class CouncilTest(unittest.TestCase):
    def setUp(self):
        SCENARIO.clear()
        CALLS.clear()
        self.tmp = tempfile.TemporaryDirectory()
        self.usage = os.path.join(self.tmp.name, "usage.jsonl")
        os.environ["MULTILLM_USAGE_LOG"] = self.usage

    def tearDown(self):
        self.tmp.cleanup()

    def ok_all(self):
        for mid in list(council.MODELS.values()) + [council.SYNTHESIZER]:
            SCENARIO[mid] = ("ok",)

    def test_classify_budget_parses_reset(self):
        err = council.classify_error(403, json.dumps(BUDGET_BODY), "openai/gpt-4.1-mini")
        self.assertEqual(err.kind, "budget")
        self.assertIn("2026-11-09", err.retry_after or "")

    def test_preflight_blocks_below_quorum_without_stage1(self):
        SCENARIO["openai/gpt-4.1-mini"] = (403, BUDGET_BODY)
        SCENARIO["google/gemini-3.1-flash-lite"] = (403, BUDGET_BODY)
        for mid in ("deepseek/deepseek-chat-v3-0324",
                    "mistralai/mistral-small-3.1-24b-instruct",
                    "meta-llama/llama-3.3-70b-instruct"):
            SCENARIO[mid] = (404, ENDPOINT_BODY)
        code, out, _ = run_main(["--json", QUESTION])
        self.assertEqual(code, 4)
        payload = json.loads(out.strip().splitlines()[-1])
        self.assertEqual(payload["error"], "quorum_not_met")
        self.assertFalse(any(c["stage1"] for c in CALLS),
                         "stage-1 prompt must not be sent when preflight blocks")

    def test_degraded_quorum_proceeds_and_labels(self):
        self.ok_all()
        SCENARIO["deepseek/deepseek-chat-v3-0324"] = (404, ENDPOINT_BODY)
        SCENARIO["mistralai/mistral-small-3.1-24b-instruct"] = (404, ENDPOINT_BODY)
        code, out, _ = run_main(["--json", QUESTION])
        self.assertEqual(code, 0)
        payload = json.loads(out.strip().splitlines()[-1])
        self.assertEqual(payload["consensus"], "CONSENSUS")
        self.assertTrue(payload["degraded"])
        self.assertEqual(payload["modelsResponded"], 3)

    def test_unparseable_ranking_is_not_fabricated(self):
        self.ok_all()
        for mid in council.MODELS.values():
            SCENARIO[mid] = ("rank_garbage",)
        responses = {n: f"r-{n}" for n in council.MODELS}
        rankings, _ = council.stage2_rank(QUESTION, responses)
        self.assertEqual(rankings, {})

    def test_resume_reuses_stage1_successes(self):
        self.ok_all()
        SCENARIO["__fail_synth__"] = True
        outdir = os.path.join(self.tmp.name, "run")
        code, _, _ = run_main(["--json", "--out-dir", outdir, QUESTION])
        self.assertNotEqual(code, 0)
        del SCENARIO["__fail_synth__"]
        CALLS.clear()
        code, out, _ = run_main(["--json", "--resume", outdir])
        self.assertEqual(code, 0)
        self.assertFalse(any(c["stage1"] for c in CALLS),
                         "resume must not re-ask models that already answered")
        self.assertEqual(json.loads(out.strip().splitlines()[-1])["consensus"], "CONSENSUS")

    def test_usage_log_written(self):
        self.ok_all()
        code, _, _ = run_main(["--json", QUESTION])
        self.assertEqual(code, 0)
        line = Path(self.usage).read_text().strip().splitlines()[-1]
        self.assertIn("models", json.loads(line))


if __name__ == "__main__":
    unittest.main()
