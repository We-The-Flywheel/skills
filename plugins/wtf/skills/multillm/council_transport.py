"""Classified, bounded OpenAI-compatible transport; no checkpoint policy."""
import datetime as dt
import json
from email.utils import parsedate_to_datetime
import re
import urllib.error
import urllib.request

ZERO_USAGE = {"prompt_tokens": 0, "completion_tokens": 0}


class CouncilError(Exception):
    def __init__(self, kind, detail, retry_after=None, status=None, usage=None):
        super().__init__(detail)
        self.kind, self.detail = kind, detail
        self.retry_after, self.status = retry_after, status
        self.usage = dict(usage or ZERO_USAGE)

    def short(self):
        return self.detail if len(self.detail) <= 140 else self.detail[:137] + "..."


def retry_time(value):
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.timestamp() if parsed.tzinfo else None
    except (ValueError, TypeError, AttributeError):
        return None


def earliest_retry(results):
    times = [r.get("retryAfter") for r in results if retry_time(r.get("retryAfter")) is not None]
    return min(times, key=retry_time) if times else None


def classify_error(status, body, model):
    message = body
    try:
        parsed = json.loads(body)
        error = parsed.get("error") if isinstance(parsed, dict) else None
        message = error.get("message", body) if isinstance(error, dict) else error or body
    except (ValueError, TypeError):
        pass
    message = " ".join(str(message).split())
    reset = re.search(r"resets?\s+(\S+)", message, re.IGNORECASE)
    retry_after = reset.group(1).rstrip(".") if reset else None
    if status == 401 or (status == 403 and "budget" not in message.lower()):
        kind = "auth"
    elif status == 402:
        kind = "credits"
    elif status == 403:
        kind = "budget"
    elif status == 404 and "endpoint" in message.lower():
        kind = "no_endpoint"
    elif status == 429:
        kind = "rate_limit"
    elif status >= 500:
        kind = "upstream"
    else:
        kind = "http"
    return CouncilError(kind, message or f"HTTP {status} for {model}", retry_after, status)


def parse_response(data, model):
    usage = dict(ZERO_USAGE)
    try:
        reported = data.get("usage", {})
        for key in usage:
            value = reported.get(key, 0)
            if type(value) is not int or value < 0:
                raise ValueError("invalid token usage")
            usage[key] = value
        content = data["choices"][0]["message"]["content"]
        if not isinstance(content, str) or not content.strip():
            raise ValueError("missing text content")
    except (KeyError, IndexError, TypeError, AttributeError, ValueError) as error:
        raise CouncilError("malformed", f"Malformed response from {model}: {error}", usage=usage) from error
    return {"content": content, "usage": usage, "model": model}


def request(url, key, model, messages, temperature, max_tokens):
    payload = json.dumps(dict(model=model, messages=messages, temperature=temperature, max_tokens=max_tokens)).encode()
    req = urllib.request.Request(url, data=payload, headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json",
        "User-Agent": "wtf-multillm/1.1", "HTTP-Referer": "https://github.com/We-The-Flywheel/skills", "X-Title": "multillm"})
    try:
        with urllib.request.urlopen(req, timeout=120) as response:
            raw = response.read()
    except urllib.error.HTTPError as error:
        classified = classify_error(error.code, error.read().decode("utf-8", errors="replace"), model)
        header = error.headers.get("Retry-After", "")
        if not classified.retry_after and header:
            try:
                when = dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=int(header)) if header.isdigit() else parsedate_to_datetime(header)
                classified.retry_after = when.isoformat()
            except (ValueError, TypeError, OverflowError):
                pass
        error.close()
        raise classified from error
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise CouncilError("network", f"Network error for {model}: {error}") from error
    try:
        data = json.loads(raw)
    except (ValueError, UnicodeError) as error:
        raise CouncilError("malformed", f"Invalid JSON response from {model}") from error
    return parse_response(data, model)
