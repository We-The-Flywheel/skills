"""Regression cases for durable stages, reporting, retries and checkpoint trust."""
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch
import test_council as base


def setUpModule():
    if base.council is None:
        base.setUpModule()


class ResumeTests(unittest.TestCase):
    setUp = base.CouncilTest.setUp
    tearDown = base.CouncilTest.tearDown
    ok_all = base.CouncilTest.ok_all

    def invoke(self, *args):
        code, out, err = base.run_main(["--json", *args])
        return code, json.loads(out.splitlines()[-1]), err

    def completed(self, *args):
        self.ok_all()
        directory = str(Path(self.tmp.name) / "run")
        code, result, _ = self.invoke("--out-dir", directory, *args, base.QUESTION)
        self.assertEqual(code, 0)
        return directory, result

    def test_partial_resume_fatal_preflight_keeps_answer_and_all_model_ids(self):
        self.ok_all()
        for name, model in base.council.MODELS.items():
            if name != "gpt":
                base.SCENARIO[model] = ("answer_error",)
        directory = str(Path(self.tmp.name) / "partial")
        code, _, _ = self.invoke("--out-dir", directory, base.QUESTION)
        self.assertEqual(code, 4)
        old = json.loads((Path(directory) / "state.json").read_text())
        self.assertEqual(list(old["responses"]), ["gpt"])
        base.SCENARIO[base.council.MODELS["gemini-lite"]] = (403, base.BUDGET_BODY)
        base.CALLS.clear()
        code, result, _ = self.invoke("--resume", directory)
        self.assertEqual(code, 4)
        self.assertEqual(len(base.CALLS), 1, "A fatal first probe must stop other probes")
        self.assertEqual(len(result["models"]), 5)
        gpt = next(row for row in result["models"] if row["name"] == "gpt")
        self.assertEqual(gpt["modelId"], base.council.MODELS["gpt"])
        self.assertEqual(json.loads((Path(directory) / "state.json").read_text())["responses"], old["responses"])

    def test_completed_resume_exact_metadata_and_completion_hook_without_provider(self):
        self.ok_all()
        base.SCENARIO[base.council.SYNTHESIZER] = (404, base.ENDPOINT_BODY)
        directory = str(Path(self.tmp.name) / "fallback")
        with patch.object(base.council, "complete") as complete:
            code, result, _ = self.invoke("--out-dir", directory, base.QUESTION)
            self.assertEqual(code, 0); self.assertTrue(result["synthesizer"]["fallback"])
            base.CALLS.clear()
            with patch.object(base.council, "API_KEY", ""):
                code, resumed, _ = self.invoke("--resume", directory)
            self.assertEqual(code, 0); self.assertEqual(resumed, result)
            self.assertEqual(base.CALLS, []); self.assertEqual(complete.call_count, 2)
            self.assertEqual(complete.call_args.args[0], result)
        self.assertEqual(len(Path(self.usage).read_text().splitlines()), 1, "Cached resume cannot re-log prior spend")

    def test_resume_binds_question_prompt_file_options_and_models_before_calls(self):
        directory, result = self.completed("--temperature", "0.2", "--min-models", "4")
        changed = Path(self.tmp.name) / "changed.txt"; changed.write_text("Different input")
        for args in [("Different input",), ("",), ("--prompt-file", str(changed)), ("--temperature", "0.3"), ("--min-models", "3"), ("--no-preflight",)]:
            base.CALLS.clear()
            code, output, _ = self.invoke("--resume", directory, *args)
            self.assertEqual(code, 4); self.assertEqual(output["error"], "checkpoint"); self.assertFalse(base.CALLS)
        with patch.dict(base.council.MODELS, {"gpt": "different/model"}):
            code, _, _ = self.invoke("--resume", directory)
            self.assertEqual(code, 4)
        self.assertEqual(self.invoke("--resume", directory)[1], result)

    def test_corrupt_or_unversioned_checkpoints_never_spend(self):
        directory, _ = self.completed()
        file = Path(directory) / "state.json"; original = file.read_text()
        corruptions = ["{", json.dumps({"responses": {"gpt": "legacy"}})]
        for mutate in [lambda s: s["scores"].append(["fake", 99]), lambda s: s["rankings"].update(gpt=["A", "A", "C", "D", "E"]), lambda s: s["output"]["models"][0].update(modelId="answer text"), lambda s: s["models"]["gpt"]["stages"].pop("diverge"), lambda s: s["usage"].append({"name": "fake"})]:
            state = json.loads(original); mutate(state); corruptions.append(json.dumps(state))
        for bad in corruptions:
            file.write_text(bad); base.CALLS.clear()
            code, result, _ = self.invoke("--resume", directory)
            self.assertEqual(code, 4); self.assertEqual(result["error"], "checkpoint")
            self.assertEqual(file.read_text(), bad); self.assertFalse(base.CALLS)
        file.write_text(original); (Path(directory) / "prompt.txt").write_text("changed prompt file")
        self.assertEqual(self.invoke("--resume", directory)[0], 4); self.assertFalse(base.CALLS)

    def test_every_cached_metadata_duplicate_is_checked(self):
        directory, _ = self.completed()
        file = Path(directory) / "state.json"; original = file.read_text()
        mutations = [lambda o: o.update(rankingsExpected=999),
                     lambda o: o["models"][0].update(status="error"),
                     lambda o: o["models"][0].update(inputTokens=99999),
                     lambda o: o.update(responded=999), lambda o: o.update(consensus="changed"),
                     lambda o: o["synthesizer"].update(inputTokens=99999),
                     lambda o: o.update(totalDurationMs=999999), lambda o: o.update(checkpoint="other")]
        for mutate in mutations:
            state = json.loads(original); mutate(state["output"]); file.write_text(json.dumps(state))
            base.CALLS.clear()
            code, result, _ = self.invoke("--resume", directory)
            self.assertEqual(code, 4); self.assertEqual(result["error"], "checkpoint"); self.assertFalse(base.CALLS)
        file.write_text(original)

    def test_atomic_failure_preserves_previous_state(self):
        from council_state import save
        directory, _ = self.completed(); file = Path(directory) / "state.json"; original = file.read_bytes()
        state = json.loads(original); state["failure"] = {"error": "fixture"}
        with patch("council_state.os.replace", side_effect=OSError("interrupted write")):
            with self.assertRaises(base.council.CouncilError):
                save(directory, state)
        self.assertEqual(file.read_bytes(), original)
        self.assertEqual(file.stat().st_mode & 0o777, 0o600)
        self.assertFalse(list(Path(directory).glob(".state.json.*")))

    def test_synthesis_retry_reuses_rankings_and_answers(self):
        self.ok_all(); base.SCENARIO["__fail_synth__"] = True
        directory = str(Path(self.tmp.name) / "synth")
        code, _, _ = self.invoke("--out-dir", directory, base.QUESTION); self.assertEqual(code, 2)
        old = json.loads((Path(directory) / "state.json").read_text())
        self.assertEqual(old["phase"], "synthesize"); self.assertEqual(len(old["rankings"]), 5)
        self.assertEqual(old["failure"]["stage"], "synthesize")
        del base.SCENARIO["__fail_synth__"]; base.CALLS.clear()
        code, _, _ = self.invoke("--resume", directory); self.assertEqual(code, 0)
        self.assertEqual([call["stage"] for call in base.CALLS], ["synthesize"])
        new = json.loads((Path(directory) / "state.json").read_text())
        for key in ("responses", "labels", "rankings", "scores"):
            self.assertEqual(old[key], new[key])

    def test_rank_permutations_for_three_four_and_five(self):
        for count in (3, 4, 5):
            expected = [chr(65 + i) for i in range(count)]
            self.assertEqual(base.council.parse_ranking(json.dumps(expected[::-1]), count), expected[::-1])
            for invalid in [[], expected[:-1], expected + ["Z"], ["A"] * count, ["Z", *expected[1:]], [1, *expected[1:]]]:
                with self.assertRaises(base.council.CouncilError):
                    base.council.parse_ranking(json.dumps(invalid), count)

    def test_zero_rankings_block_then_resume_only_ranking(self):
        self.ok_all()
        for model in base.council.MODELS.values(): base.SCENARIO[model] = ("rank_invalid", ["A", "A", "Z"])
        directory = str(Path(self.tmp.name) / "ranks")
        code, result, _ = self.invoke("--out-dir", directory, base.QUESTION)
        self.assertEqual(code, 4); self.assertEqual(result["error"], "rankings_unavailable")
        self.assertFalse(any(call["stage"] == "synthesize" for call in base.CALLS))
        self.assertEqual(json.loads((Path(directory) / "state.json").read_text())["scores"], [])
        self.ok_all(); base.CALLS.clear()
        self.assertEqual(self.invoke("--resume", directory)[0], 0)
        self.assertNotIn("diverge", [call["stage"] for call in base.CALLS])
        self.assertNotIn("preflight", [call["stage"] for call in base.CALLS])

    def test_partial_rankings_are_degraded_with_explicit_counts(self):
        self.ok_all()
        base.SCENARIO[base.council.MODELS["gpt"]] = ("rank_invalid", [])
        code, result, _ = self.invoke(base.QUESTION)
        self.assertEqual(code, 0); self.assertTrue(result["degraded"])
        self.assertEqual(result["modelsResponded"], 5); self.assertEqual(result["rankingsReceived"], 4)
        gpt = next(row for row in result["models"] if row["name"] == "gpt")
        self.assertEqual(gpt["status"], "partial"); self.assertEqual(gpt["stageStatus"]["rank"]["errorClass"], "malformed")

    def test_unavailable_models_retry_time_and_probe_usage_are_retained(self):
        self.ok_all()
        for name, date in [("deepseek", "2026-11-10T00:00:00Z"), ("mistral", "2026-11-09T01:00:00Z")]:
            base.SCENARIO[base.council.MODELS[name]] = (404, {"error": {"message": "No endpoint; resets " + date}})
        code, result, _ = self.invoke(base.QUESTION)
        self.assertEqual(code, 0); self.assertEqual(len(result["models"]), 5)
        self.assertEqual(result["retryAfter"], "2026-11-09T01:00:00Z")
        for row in result["models"]:
            if row["name"] in ("deepseek", "mistral"):
                self.assertEqual(row["stageStatus"]["preflight"]["errorClass"], "no_endpoint")
        usage = json.loads(Path(self.usage).read_text().splitlines()[-1])
        self.assertEqual(usage["inputTokens"], 100)  # 3 probes + 3 answers + 3 ranks + synthesis.

    def test_fatal_classes_never_retry_or_fallback_and_transients_are_bounded(self):
        for kind in ("budget", "auth", "credits"):
            error = base.council.CouncilError(kind, "fixture")
            with patch.object(base.council, "_chat_once", side_effect=error) as call, patch.object(base.council, "RETRY_DELAYS", [0, 0]):
                with self.assertRaises(base.council.CouncilError): base.council.chat("model", [])
                self.assertEqual(call.call_count, 1)
            with patch.object(base.council, "chat", side_effect=error) as call:
                with self.assertRaises(base.council.CouncilError): base.council.stage3_synthesize("q", {"gpt": "a"}, [["gpt", 1]])
                self.assertEqual(call.call_count, 1)
        for kind in ("network", "upstream", "rate_limit"):
            with patch.object(base.council, "_chat_once", side_effect=base.council.CouncilError(kind, "fixture")) as call, patch.object(base.council, "RETRY_DELAYS", [0, 0]):
                with self.assertRaises(base.council.CouncilError): base.council.chat("model", [])
                self.assertEqual(call.call_count, 3)

    def test_malformed_gateway_shapes_are_classified(self):
        from council_transport import parse_response
        for value in [None, [], {}, {"choices": None}, {"choices": [{"message": {"content": []}}]}, {"choices": [{"message": {"content": "ok"}}], "usage": {"prompt_tokens": -1}}]:
            with self.assertRaises(base.council.CouncilError) as caught: parse_response(value, "fixture")
            self.assertEqual(caught.exception.kind, "malformed")


if __name__ == "__main__":
    unittest.main()
