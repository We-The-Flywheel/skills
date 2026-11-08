"""One derived reporting contract for fresh results and checkpoint validation."""
from council_transport import earliest_retry


def model_status(state, name, model):
    stages = state["models"][name]["stages"]
    rows = [row for row in state["usage"] if row["name"] == name and row["stage"] != "synthesize"]
    answered, ranked = name in state["responses"], name in state["rankings"]
    failed = [row for row in stages.values() if row["status"] != "success"]
    status = "success" if answered and ranked else "partial" if answered else "error" if any(row["status"] == "error" for row in failed) else "skipped"
    return {"name": name, "modelId": model, "status": status,
            "stages": [stage for stage, row in stages.items() if row["status"] == "success"],
            "stageStatus": stages, "inputTokens": sum(r["inputTokens"] for r in rows),
            "outputTokens": sum(r["outputTokens"] for r in rows),
            **({k: failed[-1].get(k) for k in ("error", "errorClass", "retryAfter")} if failed else {})}


def summary(state, models):
    statuses = [model_status(state, name, model) for name, model in models.items()]
    return {"models": statuses, "modelsResponded": len(state["responses"]), "modelsTotal": len(models),
            "responded": len(state["responses"]), "required": state["binding"]["options"]["min_models"],
            "rankingsReceived": len(state["rankings"]), "rankingsExpected": len(state["responses"]),
            "degraded": len(state["responses"]) < len(models) or len(state["rankings"]) < len(state["responses"]),
            "retryAfter": earliest_retry(statuses + state["synthesis"][-1:]), "checkpoint": state["checkpoint"],
            "stages": {stage: {"durationMs": state["durations"].get(stage, 0),
                                "models": [name for name in models if state["models"][name]["stages"].get(stage, {}).get("status") == "success"]}
                       for stage in ("preflight", "diverge", "rank")},
            "totalDurationMs": sum(state["durations"].values()), "synthesisAttempts": state["synthesis"]}


def completed_output(state, models):
    attempt = state["synthesis"][-1]
    output = summary(state, models)
    output.update(consensus=attempt["content"].strip(), synthesizer={
        "modelId": attempt["modelId"], "fallback": attempt["modelId"] != state["binding"]["synthesizer"],
        "inputTokens": sum(row["inputTokens"] for row in state["synthesis"]),
        "outputTokens": sum(row["outputTokens"] for row in state["synthesis"])})
    output["stages"]["synthesize"] = {"durationMs": state["durations"].get("synthesize", 0), "model": attempt["modelId"]}
    return output
