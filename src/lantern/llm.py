"""SubQ API client. OpenAI-compatible chat completions, stdlib only.

The key is read from the environment or a .env file in the repo root. It is never logged.
List price, used only for the cost estimate: $0.10 / M input, $0.50 / M output.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

BASE_URL = "https://api.subq.ai/v1"
SNAP = "subq-snap-1.3"
SAVANT = "subq-savant-1.4"

INPUT_PRICE_PER_M = 0.10
OUTPUT_PRICE_PER_M = 0.50

DOTENV = Path(__file__).resolve().parents[2] / ".env"
KEY_NAMES = ("SUBQ_API_KEY", "SUBQ_SNAP_API_KEY")


@dataclass(frozen=True)
class Usage:
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    latency_s: float

    @property
    def cost_usd(self) -> float:
        """Estimate at list price. Not an invoice."""
        return (
            self.prompt_tokens * INPUT_PRICE_PER_M
            + self.completion_tokens * OUTPUT_PRICE_PER_M
        ) / 1_000_000


@dataclass(frozen=True)
class Reply:
    text: str
    usage: Usage
    model: str
    finish_reason: str | None = None


def _load_key() -> str:
    for name in KEY_NAMES:
        value = os.environ.get(name)
        if value:
            return value
    if DOTENV.is_file():
        for line in DOTENV.read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition("=")
            if name.strip() in KEY_NAMES and value.strip():
                return value.strip().strip("\"'")
    raise RuntimeError(
        "No SubQ API key found. Set SUBQ_API_KEY in the environment, "
        "or put SUBQ_API_KEY=... in a .env file in the repository root."
    )


def _log(record: dict) -> None:
    path = os.environ.get("LANTERN_LLM_LOG")
    if not path:
        return
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, sort_keys=True) + "\n")


def chat(
    model: str,
    messages: list[dict],
    *,
    max_tokens: int = 4096,
    timeout: int = 900,
    effort: str | None = None,
    retries: int = 2,
) -> Reply:
    if model.startswith("subq-snap"):
        raise ValueError(
            "Snap is a decision model. Use decide() with the Decisions API."
        )
    body = json.dumps(
        {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
            **({"reasoning_effort": effort} if effort else {}),
        }
    ).encode()
    request = urllib.request.Request(
        f"{BASE_URL}/chat/completions",
        data=body,
        headers={
            "Authorization": f"Bearer {_load_key()}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    last_error: Exception | None = None
    for attempt in range(retries + 1):
        start = time.perf_counter()
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                payload = json.loads(response.read())
            break
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            if isinstance(error, urllib.error.HTTPError):
                detail = error.read().decode("utf-8", "replace")[:500]
                error = RuntimeError(f"HTTP {error.code}: {detail}")
            last_error = error
            time.sleep(2 * (attempt + 1))
    else:
        raise RuntimeError(
            f"{model}: request failed after {retries + 1} tries: {last_error}"
        )

    latency = time.perf_counter() - start
    raw_usage = payload.get("usage") or {}
    usage = Usage(
        prompt_tokens=int(raw_usage.get("prompt_tokens", 0)),
        completion_tokens=int(raw_usage.get("completion_tokens", 0)),
        total_tokens=int(raw_usage.get("total_tokens", 0)),
        latency_s=latency,
    )
    text = payload["choices"][0]["message"].get("content") or ""
    finish_reason = payload["choices"][0].get("finish_reason")
    _log(
        {
            "model": model,
            "prompt_tokens": usage.prompt_tokens,
            "completion_tokens": usage.completion_tokens,
            "latency_s": round(latency, 3),
            "cost_usd_estimate": round(usage.cost_usd, 6),
            "finish_reason": finish_reason,
        }
    )
    return Reply(text=text, usage=usage, model=model, finish_reason=finish_reason)


def decide(
    state: str,
    questions: dict,
    *,
    model: str = SNAP,
    timeout: int = 120,
    retries: int = 2,
) -> tuple[dict, Usage]:
    """Typed decisions from Snap. One state, many questions, one call."""
    body = json.dumps({"model": model, "state": state, "questions": questions}).encode()
    request = urllib.request.Request(
        f"{BASE_URL}/systemone",
        data=body,
        headers={
            "Authorization": f"Bearer {_load_key()}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    last_error: Exception | None = None
    for attempt in range(retries + 1):
        start = time.perf_counter()
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                payload = json.loads(response.read())
            break
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            if isinstance(error, urllib.error.HTTPError):
                detail = error.read().decode("utf-8", "replace")[:500]
                error = RuntimeError(f"HTTP {error.code}: {detail}")
            last_error = error
            time.sleep(2 * (attempt + 1))
    else:
        raise RuntimeError(
            f"{model}: decision failed after {retries + 1} tries: {last_error}"
        )

    latency = time.perf_counter() - start
    raw_usage = payload.get("usage") or {}
    usage = Usage(
        prompt_tokens=int(raw_usage.get("input_tokens", 0)),
        completion_tokens=int(raw_usage.get("output_tokens", 0)),
        total_tokens=int(raw_usage.get("input_tokens", 0))
        + int(raw_usage.get("output_tokens", 0)),
        latency_s=latency,
    )
    _log(
        {
            "model": model,
            "kind": "decision",
            "questions": len(questions),
            "prompt_tokens": usage.prompt_tokens,
            "latency_s": round(latency, 3),
            "cost_usd_estimate": round(usage.cost_usd, 6),
        }
    )
    return payload["answers"], usage


def extract_json(text: str | None):
    """Take the first full JSON value. Empty replies are a named error, not a crash."""
    if not text:
        raise ValueError(
            "empty reply: the model returned no text (it may have spent all output tokens on reasoning)"
        )
    decoder = json.JSONDecoder()
    for index, char in enumerate(text):
        if char in "[{":
            try:
                value, _ = decoder.raw_decode(text[index:])
            except json.JSONDecodeError:
                continue
            return value
    raise ValueError(f"no JSON found in reply: {text[:200]!r}")
