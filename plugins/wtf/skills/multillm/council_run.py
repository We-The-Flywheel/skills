"""Durable stage orchestration and honest completion/reporting metadata."""
import json
import os
import pathlib
import time
from council_state import save, scores_for
from council_transport import CouncilError
from council_result import summary, completed_output


class Blocked(Exception):
    def __init__(self, code, output):
        self.code, self.output = code, output


class CouncilRun:
    def __init__(self, api, state, directory):
        self.api, self.state, self.directory = api, state, directory
        self.new_usage = len(state["usage"])
        self.options = state["binding"]["options"]
        self.question = state["binding"]["question"]

    def checkpoint(self):
        save(self.directory, self.state)

    def record(self, stage, entry):
        self.state["models"][entry["name"]]["stages"][stage] = dict(entry)
        self.state["usage"].append({**entry, "stage": stage})
        self.checkpoint()

    def record_answer(self, responses, entry):
        self.state["responses"] = dict(responses)
        self.record("diverge", entry)

    def record_rank(self, rankings, entry):
        self.state["rankings"] = dict(rankings)
        self.state["scores"] = scores_for(rankings, self.state["labels"])
        self.record("rank", entry)

    def record_synthesis(self, entry):
        self.state["synthesis"].append(dict(entry))
        self.state["usage"].append({**entry, "stage": "synthesize"})
        self.checkpoint()

    def stage(self, name, operation):
        self.api.emit_progress("stage_start", stage=name)
        start = time.monotonic()
        try:
            return operation()
        finally:
            elapsed = int((time.monotonic() - start) * 1000)
            self.state["durations"][name] = self.state["durations"].get(name, 0) + elapsed
            self.api.emit_progress("stage_done", stage=name, duration_ms=elapsed)

    def fatal(self, entries):
        return any(e.get("errorClass") in self.api.FATAL_KINDS for e in entries)

    def summary(self):
        return summary(self.state, self.api.MODELS)

    def block(self, code, error, detail):
        self.state["failure"] = {"stage": self.state["phase"], "error": error, "detail": detail}
        self.checkpoint()
        output = {**self.summary(), **self.state["failure"]}
        self.api.emit_progress("blocked", **output)
        raise Blocked(code, output)

    def answers(self):
        pending = {n: m for n, m in self.api.MODELS.items() if n not in self.state["responses"]}
        live = pending
        if self.options["preflight"] and pending:
            live, results = self.stage("preflight", lambda: self.api.preflight(pending, on_result=lambda row: self.record("preflight", row)))
            if self.fatal(results) or len(live) + len(self.state["responses"]) < self.options["min_models"]:
                self.block(4, "quorum_not_met", "Preflight blocked; no unanswered model received the full prompt.")
        self.state["phase"] = "diverge"
        self.checkpoint()
        _, entries = self.stage("diverge", lambda: self.api.stage1_diverge(self.question, live, self.options["temperature"], self.state["responses"], self.record_answer))
        count = len(self.state["responses"])
        if self.fatal(entries) or count < self.options["min_models"]:
            self.block(2 if not count else 4, "all_models_failed" if not count else "quorum_not_met", "Answer quorum was not met or a key-wide failure stopped the run.")
        self.state["phase"] = "rank"
        self.state["labels"] = [name for name in self.api.MODELS if name in self.state["responses"]]
        self.checkpoint()

    def rankings(self):
        _, entries = self.stage("rank", lambda: self.api.stage2_rank(self.question, self.state["responses"], self.state["rankings"], self.state["labels"], self.record_rank))
        if self.fatal(entries):
            self.block(4, "key_failure", "Key-wide ranking failure; synthesis was not attempted.")
        if not self.state["rankings"]:
            self.block(4, "rankings_unavailable", "No valid peer rankings; resume to retry ranking. No ordering was invented.")
        self.state["scores"] = self.api.compute_scores(self.state["rankings"], self.state["labels"])
        self.state["phase"] = "synthesize"
        self.checkpoint()

    def synthesize(self):
        successful = self.state["synthesis"] and self.state["synthesis"][-1]["status"] == "success"
        if not successful:
            try:
                self.stage("synthesize", lambda: self.api.stage3_synthesize(
                    self.question, self.state["responses"], self.state["scores"], self.record_synthesis))
            except CouncilError as error:
                self.block(4 if error.kind in self.api.FATAL_KINDS else 2, "synthesis_failed", error.short())
        else:
            self.api.emit_progress("recovered", stage="synthesize", checkpoint=self.directory)
        output = completed_output(self.state, self.api.MODELS)
        self.state.update(phase="complete", failure=None, output=output)
        self.checkpoint()
        return output

    def log_usage(self):
        rows = self.state["usage"][self.new_usage:]
        if not rows:
            return
        per_model = {}
        for row in rows:
            name = row["modelId"] + " (synth)" if row["stage"] == "synthesize" else row["name"]
            entry = per_model.setdefault(name, {"inputTokens": 0, "outputTokens": 0})
            for key in entry:
                entry[key] += row[key]
        value = {"date": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "models": per_model,
                 "inputTokens": sum(e["inputTokens"] for e in per_model.values()),
                 "outputTokens": sum(e["outputTokens"] for e in per_model.values()),
                 "degraded": self.summary()["degraded"], "modelsResponded": len(self.state["responses"]),
                 "checkpoint": self.directory, "totalDurationMs": sum(self.state["durations"].values())}
        target = pathlib.Path(os.environ.get("MULTILLM_USAGE_LOG", str(pathlib.Path(__file__).parent / "usage_log.jsonl"))).expanduser()
        try:
            with target.open("a") as handle:
                handle.write(json.dumps(value) + "\n")
        except OSError as error:
            self.api.emit_progress("warning", message="Usage log could not be written: " + str(error))

    def run(self):
        if self.state["phase"] == "complete":
            self.api.emit_progress("cached", checkpoint=self.directory)
            return self.state["output"]
        recovering = self.state["phase"] == "synthesize" and self.state["synthesis"] and self.state["synthesis"][-1]["status"] == "success"
        if not self.api.API_KEY and not recovering:
            raise CouncilError("auth", "Set OPENROUTER_API_KEY or the gateway URL and token before provider calls.")
        try:
            if self.state["phase"] in ("preflight", "diverge"):
                self.answers()
            if self.state["phase"] == "rank":
                self.rankings()
            return self.synthesize()
        finally:
            self.log_usage()
