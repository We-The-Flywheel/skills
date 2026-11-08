"""Real wrapper subprocesses against the local fake gateway; no provider spend."""
import json
import os
from pathlib import Path
import subprocess
import unittest
import test_council as base


def setUpModule():
    if base.council is None:
        base.setUpModule()


class CliTests(unittest.TestCase):
    setUp = base.CouncilTest.setUp
    tearDown = base.CouncilTest.tearDown
    ok_all = base.CouncilTest.ok_all

    def invoke(self, *args):
        env = {**os.environ, "MULTILLM_COMPLETION_MARKER": str(Path(self.tmp.name) / "completion.json"), "PYTHONDONTWRITEBYTECODE": "1", "OPENROUTER_API_KEY": ""}
        proc = subprocess.run(["bash", str(base.COUNCIL_PATH.with_suffix(".sh")), *args],
                              capture_output=True, text=True, timeout=30, env=env)
        return proc, json.loads(proc.stdout.splitlines()[-1]) if proc.stdout.strip() else None

    def test_prompt_file_resume_and_cached_result_with_progress(self):
        self.ok_all()
        root = Path(self.tmp.name); prompt = root / "prompt with spaces.txt"
        prompt.write_text(base.QUESTION)
        directory = str(root / "checkpoint with spaces")
        base.SCENARIO["__fail_synth__"] = True
        base.SCENARIO["__fail_synth_status__"] = 400  # Permanent HTTP failure: no retry waits.
        proc, failure = self.invoke("--json", "--temperature", "0.2", "--out-dir", directory, "--prompt-file", str(prompt))
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertEqual(failure["error"], "synthesis_failed")
        self.assertEqual(len(json.loads((Path(directory) / "state.json").read_text())["rankings"]), 5)
        self.assertTrue(all(c["temperature"] == 0.2 for c in base.CALLS if c["stage"] == "diverge"))
        del base.SCENARIO["__fail_synth__"]; base.CALLS.clear()
        proc, result = self.invoke("--json", "--resume", directory)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual([call["stage"] for call in base.CALLS], ["synthesize"])
        self.assertEqual(result["modelsResponded"], 5)
        self.assertEqual(result["rankingsReceived"], 5)
        self.assertEqual([json.loads(line)["event"] for line in proc.stderr.splitlines()], ["stage_start", "stage_done"])
        base.CALLS.clear()
        proc, cached = self.invoke("--json", "--resume", directory)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(cached, result); self.assertEqual(base.CALLS, [])
        self.assertEqual(json.loads(proc.stderr.splitlines()[0])["event"], "cached")
        proc, rejection = self.invoke("--json", "--resume", directory, "changed question")
        self.assertEqual(proc.returncode, 4); self.assertEqual(rejection["error"], "checkpoint")
        self.assertEqual(base.CALLS, [])

    def test_wrapper_no_args_and_classified_malformed_gateway(self):
        proc, result = self.invoke()
        self.assertEqual(proc.returncode, 1); self.assertIsNone(result)
        for model in base.council.MODELS.values():
            base.SCENARIO[model] = ("raw_json", "not JSON")
        proc, result = self.invoke("--json", base.QUESTION)
        self.assertEqual(proc.returncode, 4, proc.stderr)
        self.assertEqual(result["modelsResponded"], 0)
        self.assertEqual(len(base.CALLS), 5, "Malformed payloads must not be retried")
        self.assertTrue(all(m["errorClass"] == "malformed" for m in result["models"]))
        self.assertEqual(len(proc.stdout.splitlines()), 1, "JSON stdout must end with the full result")


if __name__ == "__main__":
    unittest.main()
