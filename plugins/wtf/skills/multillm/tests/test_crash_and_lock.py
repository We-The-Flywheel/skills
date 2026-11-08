"""Process-boundary regressions for durable synthesis and exclusive resume."""
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import unittest
import test_council as base


def setUpModule():
    if base.council is None:
        base.setUpModule()


class ProcessTests(unittest.TestCase):
    setUp = base.CouncilTest.setUp
    tearDown = base.CouncilTest.tearDown
    ok_all = base.CouncilTest.ok_all

    def env(self):
        return {**os.environ, "PYTHONDONTWRITEBYTECODE": "1",
                "MULTILLM_COMPLETION_MARKER": str(Path(self.tmp.name) / "completion.json")}

    def command(self, *args):
        return ["bash", str(base.COUNCIL_PATH.with_suffix(".sh")), "--json", *args]

    def test_crash_after_successful_synthesis_recovers_content_and_releases_lock(self):
        self.ok_all(); directory = str(Path(self.tmp.name) / "crash")
        # Exit immediately after the successful attempt's real atomic checkpoint.
        script = '''import os, sys
sys.path.insert(0, sys.argv.pop(1))
import council
from council_run import CouncilRun
original = CouncilRun.record_synthesis
def crash(self, entry):
    original(self, entry)
    if entry["status"] == "success": os._exit(73)
CouncilRun.record_synthesis = crash
council.main()
'''
        args = [sys.executable, "-B", "-c", script, str(base.COUNCIL_PATH.parent), "--json", "--out-dir", directory, base.QUESTION]
        proc = subprocess.run(args, capture_output=True, text=True, timeout=30, env=self.env())
        self.assertEqual(proc.returncode, 73, proc.stderr)
        file = Path(directory) / "state.json"; state = json.loads(file.read_text())
        self.assertEqual(state["phase"], "synthesize")
        self.assertEqual(state["synthesis"][-1]["content"], "CONSENSUS")
        lock_inode = (Path(directory) / ".council.lock").stat().st_ino
        base.CALLS.clear()
        resumed = subprocess.run(self.command("--resume", directory), capture_output=True, text=True, timeout=30, env=self.env())
        self.assertEqual(resumed.returncode, 0, resumed.stderr)
        self.assertEqual(json.loads(resumed.stdout)["consensus"], "CONSENSUS")
        self.assertEqual(base.CALLS, [], "A durably completed synthesis must not be paid for twice")
        self.assertEqual(json.loads(file.read_text())["phase"], "complete")
        self.assertEqual((Path(directory) / ".council.lock").stat().st_ino, lock_inode)
        self.assertIn('"event": "recovered"', resumed.stderr)

    def test_simultaneous_resumes_reject_second_before_provider_call(self):
        self.ok_all(); directory = str(Path(self.tmp.name) / "parallel")
        base.SCENARIO["__fail_synth__"] = True; base.SCENARIO["__fail_synth_status__"] = 400
        first = subprocess.run(self.command("--out-dir", directory, base.QUESTION), capture_output=True, text=True, timeout=30, env=self.env())
        self.assertEqual(first.returncode, 2, first.stderr)
        del base.SCENARIO["__fail_synth__"]; base.CALLS.clear()
        entered, release = threading.Event(), threading.Event()
        base.SCENARIO["__hold_synth__"] = (entered, release)
        active = subprocess.Popen(self.command("--resume", directory), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=self.env())
        try:
            self.assertTrue(entered.wait(5), "First resume must reach the held gateway request")
            rejected = subprocess.run(self.command("--resume", directory), capture_output=True, text=True, timeout=5, env=self.env())
            self.assertEqual(rejected.returncode, 4, rejected.stderr)
            self.assertIn("already in use", json.loads(rejected.stdout)["detail"])
            self.assertEqual([call["stage"] for call in base.CALLS], ["synthesize"])
        finally:
            release.set()
            out, err = active.communicate(timeout=20)
        self.assertEqual(active.returncode, 0, err)
        self.assertEqual(json.loads(out)["consensus"], "CONSENSUS")
        state = json.loads((Path(directory) / "state.json").read_text())
        self.assertEqual(len(state["synthesis"]), 3)  # Earlier primary/fallback errors plus one success.


if __name__ == "__main__":
    unittest.main()
