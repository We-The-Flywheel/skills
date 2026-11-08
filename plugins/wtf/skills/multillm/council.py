#!/usr/bin/env python3
"""Offline-testable, resumable multi-model deliberation over an HTTP gateway."""
import argparse
import json
import math
import os
import pathlib
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from types import SimpleNamespace

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from council_transport import CouncilError, classify_error, earliest_retry, request
from council_state import atomic_write, fresh, load, save, valid_ranking, scores_for
from council_completion import complete
from council_lock import LOCK_NAME, run_lock


def _load_env_shared():
    found = {}
    envfile = pathlib.Path.home() / ".env.shared"
    if envfile.is_file():
        for line in envfile.read_text().splitlines():
            key, sep, value = line.strip().removeprefix("export ").partition("=")
            if sep and key in ("AI_GATEWAY_OPENROUTER_URL", "MULTILLM_GATEWAY_TOKEN", "OPENROUTER_API_KEY"):
                found.setdefault(key, value.strip().strip("'\""))
    return found


_shared = _load_env_shared()
GATEWAY_URL = os.environ.get("AI_GATEWAY_OPENROUTER_URL") or _shared.get("AI_GATEWAY_OPENROUTER_URL", "")
GATEWAY_TOKEN = os.environ.get("MULTILLM_GATEWAY_TOKEN") or _shared.get("MULTILLM_GATEWAY_TOKEN", "")
API_URL = GATEWAY_URL.rstrip("/") + "/chat/completions" if GATEWAY_URL and GATEWAY_TOKEN else "https://openrouter.ai/api/v1/chat/completions"
API_KEY = GATEWAY_TOKEN if GATEWAY_URL and GATEWAY_TOKEN else os.environ.get("OPENROUTER_API_KEY") or _shared.get("OPENROUTER_API_KEY", "")
MODELS = {
    "gemini-lite": "google/gemini-3.1-flash-lite",
    "gpt": "openai/gpt-4.1-mini",
    "deepseek": "deepseek/deepseek-chat-v3-0324",
    "mistral": "mistralai/mistral-small-3.1-24b-instruct",
    "llama": "meta-llama/llama-3.3-70b-instruct",
}
SYNTHESIZER = "google/gemini-3-flash-preview"
DEFAULT_MIN_MODELS = 3
RETRY_DELAYS = [2, 6]
RETRYABLE_KINDS = {"rate_limit", "upstream", "network"}
FATAL_KINDS = {"auth", "credits", "budget"}


def emit_progress(event, **data):
    print(json.dumps({"event": event, **data}), file=sys.stderr, flush=True)


def _chat_once(model, messages, temperature, max_tokens):
    return request(API_URL, API_KEY, model, messages, temperature, max_tokens)


def chat(model, messages, temperature=0.7, max_tokens=2048):
    usage = {"prompt_tokens": 0, "completion_tokens": 0}
    for attempt in range(len(RETRY_DELAYS) + 1):
        try:
            result = _chat_once(model, messages, temperature, max_tokens)
            result["usage"] = {key: usage[key] + result["usage"][key] for key in usage}
            return result
        except CouncilError as error:
            usage = {key: usage[key] + error.usage[key] for key in usage}
            if error.kind not in RETRYABLE_KINDS or attempt == len(RETRY_DELAYS):
                error.usage = usage
                raise
            time.sleep(RETRY_DELAYS[attempt])
    raise AssertionError("unreachable")


def result_entry(name, model, result=None, error=None):
    usage = result["usage"] if result else error.usage
    entry = {"name": name, "modelId": model, "status": "success" if result else "error",
             "inputTokens": usage["prompt_tokens"], "outputTokens": usage["completion_tokens"]}
    if error:
        entry.update(error=error.short(), errorClass=error.kind, retryAfter=error.retry_after)
    return entry


def preflight(models, on_result=None):
    """Sequential tiny probes stop new spend immediately on a key-wide failure."""
    live, results, fatal = {}, [], None
    for name, model in models.items():
        if fatal:
            entry = {"name": name, "modelId": model, "status": "skipped", "errorClass": "not_run",
                     "error": "Not probed after key-wide " + fatal.kind, "retryAfter": fatal.retry_after,
                     "inputTokens": 0, "outputTokens": 0}
        else:
            try:
                result = chat(model, [{"role": "user", "content": "ping"}], temperature=0, max_tokens=1)
                live[name] = model
                entry = result_entry(name, model, result=result)
            except CouncilError as error:
                entry = result_entry(name, model, error=error)
                if error.kind in FATAL_KINDS:
                    fatal = error
        results.append(entry)
        emit_progress("model_done", stage="preflight", model=name, status=entry["status"])
        if on_result:
            on_result(entry)
    return live, results


def stage1_diverge(question, models, temperature=0.7, saved=None, on_result=None):
    responses, entries = dict(saved or {}), []
    pending = {n: m for n, m in models.items() if n not in responses}
    with ThreadPoolExecutor(max_workers=len(pending) or 1) as pool:
        futures = {pool.submit(chat, model, [{"role": "user", "content": question}], temperature): name for name, model in pending.items()}
        for future in as_completed(futures):
            name = futures[future]
            try:
                result = future.result()
                responses[name] = result["content"]
                entry = result_entry(name, models[name], result=result)
            except CouncilError as error:
                entry = result_entry(name, models[name], error=error)
            entries.append(entry)
            emit_progress("model_done", stage="diverge", model=name, status=entry["status"])
            if on_result:
                on_result(responses, entry)
    return responses, entries


def parse_ranking(raw, count):
    candidates = [raw.strip()]
    start, end = raw.find("["), raw.rfind("]")
    if 0 <= start < end:
        candidates.append(raw[start:end + 1])
    for candidate in candidates:
        try:
            ranking = json.loads(candidate)
            if valid_ranking(ranking, count):
                return ranking
        except ValueError:
            pass
    raise CouncilError("malformed", "Ranking must be an exact permutation of the response labels.")


def stage2_rank(question, responses, saved=None, labels=None, on_result=None):
    labels = labels or [name for name in MODELS if name in responses]
    block = "\n\n".join(f"--- Response {chr(65+i)} ---\n{responses[name]}" for i, name in enumerate(labels))
    expected = json.dumps([chr(65+i) for i in range(len(labels))])
    prompt = f'You are evaluating responses to this question:\n{question}\n\n{block}\n\nRank these responses from best to worst by accuracy, completeness, clarity and usefulness. Reply only with a JSON permutation of these labels: {expected}'
    rankings, entries = dict(saved or {}), []

    def rank(name):
        result = chat(MODELS[name], [{"role": "user", "content": prompt}], temperature=0.3)
        try:
            return parse_ranking(result["content"], len(labels)), result
        except CouncilError as error:
            error.usage = result["usage"]
            raise

    with ThreadPoolExecutor(max_workers=len(labels) or 1) as pool:
        futures = {pool.submit(rank, name): name for name in labels if name not in rankings}
        for future in as_completed(futures):
            name = futures[future]
            try:
                ranking, result = future.result()
                rankings[name] = ranking
                entry = result_entry(name, MODELS[name], result=result)
            except CouncilError as error:
                entry = result_entry(name, MODELS[name], error=error)
            entries.append(entry)
            emit_progress("model_done", stage="rank", model=name, status=entry["status"])
            if on_result:
                on_result(rankings, entry)
    return rankings, entries


def compute_scores(rankings, labels):
    if not rankings:
        raise CouncilError("ranking", "No valid peer rankings; synthesis is blocked.")
    return scores_for(rankings, labels)


def stage3_synthesize(question, responses, scored, on_result=None):
    if not scored:
        raise CouncilError("ranking", "Synthesis requires actual peer scores.")
    block = "\n\n".join(f"--- {name} (peer average {score:.2f}) ---\n{responses[name]}" for name, score in scored)
    prompt = f'You are synthesizing multiple AI perspectives into a single consensus answer.\nQuestion: {question}\n\nResponses ordered by peer ranking (equal averages are ties):\n{block}\n\nLead with the strongest supported points, retain unique valid insights, note disagreements, and provide a clear actionable conclusion. Be concise and do not mention model names.'
    usage = {"prompt_tokens": 0, "completion_tokens": 0}
    for index, model in enumerate([SYNTHESIZER, MODELS[scored[0][0]]]):
        try:
            result = chat(model, [{"role": "user", "content": prompt}], temperature=0.5)
            entry = {**result_entry("synthesizer", model, result=result), "content": result["content"]}
        except CouncilError as error:
            entry = result_entry("synthesizer", model, error=error)
            if on_result:
                on_result(entry)
            usage = {k: usage[k] + error.usage[k] for k in usage}
            if error.kind in FATAL_KINDS or index == 1:
                raise
            continue
        if on_result:
            on_result(entry)
        usage = {k: usage[k] + result["usage"][k] for k in usage}
        return result["content"], usage, model, index == 1
    raise AssertionError("unreachable")


def _parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--temperature", type=float)
    parser.add_argument("--min-models", type=int)
    parser.add_argument("--no-preflight", action="store_false", dest="preflight", default=None)
    target = parser.add_mutually_exclusive_group()
    target.add_argument("--out-dir")
    target.add_argument("--resume")
    parser.add_argument("--prompt-file")
    parser.add_argument("question", nargs="*")
    return vars(parser.parse_args(argv))


def prepare_run(opts):
    question = " ".join(opts["question"]).strip()
    if opts["prompt_file"]:
        if question:
            raise CouncilError("input", "Choose positional text or --prompt-file, not both.")
        question = pathlib.Path(opts["prompt_file"]).read_text().strip()
    directory = opts["resume"] or opts["out_dir"]
    state = load(directory, MODELS, SYNTHESIZER) if opts["resume"] else None
    defaults = state["binding"]["options"] if state else {"temperature": 0.7, "min_models": DEFAULT_MIN_MODELS, "preflight": True}
    options = {key: defaults[key] if opts[key] is None else opts[key] for key in defaults}
    if state:
        supplied_prompt = bool(opts["question"]) or opts["prompt_file"] is not None
        if (supplied_prompt and question != state["binding"]["question"]) or options != defaults:
            raise CouncilError("checkpoint", "Resume input/options differ from the saved request; no provider calls made.")
        return state, directory
    if not question:
        raise CouncilError("input", "Supply a question or --prompt-file.")
    if not math.isfinite(options["temperature"]) or not 0 <= options["temperature"] <= 2 or not 1 <= options["min_models"] <= len(MODELS):
        raise CouncilError("input", "Temperature must be 0–2 and quorum 1–5.")
    if directory and pathlib.Path(directory).exists() and any(p.name != LOCK_NAME for p in pathlib.Path(directory).iterdir()):
        raise CouncilError("checkpoint", "Output directory is not empty; use --resume or a fresh directory.")
    state = fresh(question, options, MODELS, SYNTHESIZER, directory)
    if directory:
        atomic_write(pathlib.Path(directory) / "prompt.txt", question)
        save(directory, state)
    return state, directory


def main():
    from council_run import CouncilRun, Blocked
    opts = _parse_args(sys.argv[1:])
    try:
        with run_lock(opts["resume"] or opts["out_dir"]):
            state, directory = prepare_run(opts)
            runner = CouncilRun(SimpleNamespace(**globals()), state, directory)
            output = runner.run()
            try:
                complete(output)
            except OSError as error:
                print(f"warn: completion marker failed: {error}", file=sys.stderr)
        if opts["json"]:
            print(json.dumps(output))
        else:
            print(f"CONSENSUS — {output['modelsResponded']}/{output['modelsTotal']} responses, {output['rankingsReceived']} rankings" + (" — DEGRADED" if output["degraded"] else ""))
            print(output["consensus"])
    except Blocked as blocked:
        if opts["json"]:
            print(json.dumps(blocked.output))
        raise SystemExit(blocked.code)
    except (CouncilError, OSError) as error:
        kind = error.kind if isinstance(error, CouncilError) else "checkpoint"
        print(f"COUNCIL BLOCKED — {kind}: {error}", file=sys.stderr)
        if opts["json"]:
            print(json.dumps({"error": kind, "detail": str(error), "checkpoint": opts["resume"] or opts["out_dir"]}))
        raise SystemExit(4 if kind == "checkpoint" else 1)


if __name__ == "__main__":
    main()
