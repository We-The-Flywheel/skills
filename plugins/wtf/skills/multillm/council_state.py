"""Versioned checkpoint binding, validation and atomic persistence."""
import hashlib
import json
import math
import os
import pathlib
import tempfile
from council_transport import CouncilError
from council_result import completed_output

SCHEMA = "multillm-checkpoint/1"
PHASES = ("preflight", "diverge", "rank", "synthesize", "complete")


def valid_ranking(ranking, count):
    expected = {chr(65 + i) for i in range(count)}
    return isinstance(ranking, list) and len(ranking) == count and all(isinstance(v, str) for v in ranking) and set(ranking) == expected


def scores_for(rankings, labels):
    if not rankings:
        return []
    if not all(valid_ranking(r, len(labels)) for r in rankings.values()):
        raise CouncilError("checkpoint", "Invalid stored ranking permutation.")
    return sorted([[name, sum(r.index(chr(65 + i)) + 1 for r in rankings.values()) / len(rankings)]
                   for i, name in enumerate(labels)], key=lambda row: row[1])


def binding(question, options, models, synthesizer):
    return {"question": question, "promptSha256": hashlib.sha256(question.encode()).hexdigest(),
            "models": models, "synthesizer": synthesizer, "options": options}


def fresh(question, options, models, synthesizer, directory=None):
    return {"schema": SCHEMA, "checkpoint": directory, "binding": binding(question, options, models, synthesizer), "phase": "preflight",
            "responses": {}, "labels": [], "rankings": {}, "scores": [], "synthesis": [], "usage": [],
            "models": {name: {"modelId": model, "stages": {}} for name, model in models.items()},
            "durations": {}, "failure": None, "output": None}


def require(condition, message):
    if not condition:
        raise CouncilError("checkpoint", "Checkpoint rejected: " + message + ". Original files retained; use a fresh directory for a new run.")


def validate(state, models, synthesizer):
    require(isinstance(state, dict) and state.get("schema") == SCHEMA, "unsupported or unversioned schema")
    require("checkpoint" in state and (state["checkpoint"] is None or isinstance(state["checkpoint"], str)), "invalid checkpoint metadata")
    bound = state.get("binding")
    require(isinstance(bound, dict), "missing request binding")
    question, options = bound.get("question"), bound.get("options")
    require(isinstance(question, str) and bool(question.strip()), "missing prompt")
    require(isinstance(options, dict) and set(options) == {"temperature", "min_models", "preflight"}, "invalid options")
    require(type(options["temperature"]) in (int, float) and math.isfinite(options["temperature"]) and 0 <= options["temperature"] <= 2, "invalid temperature")
    require(type(options["min_models"]) is int and 1 <= options["min_models"] <= len(models) and type(options["preflight"]) is bool, "invalid quorum or preflight option")
    require(bound == binding(question, options, models, synthesizer), "prompt digest, model IDs or synthesizer changed")
    require(state.get("phase") in PHASES, "invalid phase")
    for field in ("responses", "rankings", "models", "durations"):
        require(isinstance(state.get(field), dict), "invalid " + field)
    for field in ("labels", "scores", "synthesis", "usage"):
        require(isinstance(state.get(field), list), "invalid " + field)
    require(set(state["models"]) == set(models), "missing configured model status")
    for name, value in state["models"].items():
        require(isinstance(value, dict) and value.get("modelId") == models[name] and isinstance(value.get("stages"), dict), "invalid model metadata")
        for entry in value["stages"].values():
            require(isinstance(entry, dict) and entry.get("modelId") == models[name] and entry.get("status") in ("success", "error", "skipped"), "invalid stage metadata")
    require(set(state["responses"]) <= set(models) and all(isinstance(v, str) and v.strip() for v in state["responses"].values()), "invalid answers")
    require(set(state["rankings"]) <= set(state["responses"]), "unknown ranker")
    require(all(valid_ranking(r, len(state["labels"])) for r in state["rankings"].values()), "invalid rank permutation")
    if state["phase"] in ("rank", "synthesize", "complete"):
        require(state["labels"] == [n for n in models if n in state["responses"]], "answer labels changed")
        require(len(state["responses"]) >= options["min_models"], "answer quorum missing")
        require(state["scores"] == scores_for(state["rankings"], state["labels"]), "scores differ from actual rankings")
    else:
        require(not state["labels"] and not state["rankings"] and not state["scores"], "rank data in unfinished answer stage")
    if state["phase"] in ("synthesize", "complete"):
        require(bool(state["rankings"]), "no valid peer rankings")
    validate_attempts(state, models, synthesizer)
    require(all(type(v) in (int, float) and math.isfinite(v) and v >= 0 for v in state["durations"].values()), "invalid durations")
    require(state.get("failure") is None or isinstance(state["failure"], dict), "invalid failure")
    if state["phase"] == "complete":
        validate_output(state, models)
    else:
        require(state.get("output") is None, "completed output in unfinished state")
    return state


def validate_attempts(state, models, synthesizer):
    for name, value in state["models"].items():
        stages = value["stages"]
        require(set(stages) <= {"preflight", "diverge", "rank"}, "unknown model stage")
        for stage, entry in stages.items():
            validate_entry(entry, name, models[name])
            require({**entry, "stage": stage} in state["usage"], "stage absent from usage ledger")
        for stage, field in (("diverge", "responses"), ("rank", "rankings")):
            require((stages.get(stage, {}).get("status") == "success") == (name in state[field]), "stage/result mismatch")
    require(not state["synthesis"] or state["phase"] in ("synthesize", "complete"), "synthesis in unfinished ranking stage")
    for entry in state["synthesis"]:
        require(isinstance(entry, dict), "invalid synthesis attempt")
        require(entry.get("modelId") in [synthesizer, *models.values()], "unknown synthesis model")
        validate_entry(entry, "synthesizer", entry["modelId"])
        if entry["status"] == "success":
            require(isinstance(entry.get("content"), str) and bool(entry["content"].strip()), "missing successful synthesis content")
            require(entry is state["synthesis"][-1], "attempt after successful synthesis")
        require({**entry, "stage": "synthesize"} in state["usage"], "synthesis absent from usage ledger")
    for row in state["usage"]:
        require(isinstance(row, dict), "invalid usage row")
        stage, name = row.get("stage"), row.get("name")
        if stage == "synthesize":
            require({k: v for k, v in row.items() if k != "stage"} in state["synthesis"], "unknown synthesis usage")
        else:
            require(stage in {"preflight", "diverge", "rank"} and name in models, "unknown usage stage/model")
            validate_entry(row, name, models[name])


def validate_entry(entry, name, model):
    require(isinstance(entry, dict) and entry.get("name") == name and entry.get("modelId") == model, "invalid attempt identity")
    require(entry.get("status") in ("success", "error", "skipped"), "invalid attempt status")
    require(all(type(entry.get(k)) is int and entry[k] >= 0 for k in ("inputTokens", "outputTokens")), "invalid usage")
    if entry["status"] != "success":
        require(isinstance(entry.get("error"), str) and isinstance(entry.get("errorClass"), str), "missing classified failure")
        require(entry.get("retryAfter") is None or isinstance(entry["retryAfter"], str), "invalid retry time")


def validate_output(state, models):
    require(state["failure"] is None, "completed state retains a failure")
    require(state["synthesis"] and state["synthesis"][-1]["status"] == "success", "missing successful synthesis")
    require(state.get("output") == completed_output(state, models), "completed output differs from durable results and usage ledger")


def atomic_write(file, content):
    file = pathlib.Path(file)
    file.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", dir=file.parent, prefix="." + file.name + ".", delete=False) as handle:
            temporary = handle.name
            handle.write(content); handle.flush(); os.fsync(handle.fileno())
        os.replace(temporary, file)
        temporary = None
        directory = os.open(file.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        if temporary:
            os.unlink(temporary)


def save(directory, state):
    if directory:
        try:
            atomic_write(pathlib.Path(directory) / "state.json", json.dumps(state, indent=2))
        except OSError as error:
            raise CouncilError("checkpoint", "Checkpoint write failed; no further stage will be started: " + str(error)) from error


def load(directory, models, synthesizer):
    try:
        state = json.loads((pathlib.Path(directory) / "state.json").read_text())
        validate(state, models, synthesizer)
        require((pathlib.Path(directory) / "prompt.txt").read_text() == state["binding"]["question"], "prompt file differs from binding")
        return state
    except (OSError, ValueError, TypeError, KeyError) as error:
        raise CouncilError("checkpoint", "Cannot read a valid checkpoint; original files retained: " + str(error)) from error
