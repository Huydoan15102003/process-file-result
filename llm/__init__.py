"""The one shared LLM, on a vLLM server (OpenAI-compatible API).

Which server and model come from the environment, or from `llm.env` at the project root
(KEY=VALUE lines, git-ignored because it holds the token; the environment wins over the file):

    LLM_BASE_URL    server root, e.g. https://<ip>:<port> of the Vast.ai instance
    LLM_MODEL       model name as the server knows it, default RedHatAI/gemma-4-31B-it-FP8-dynamic
    LLM_API_KEY     sent as "Authorization: Bearer ..." when set (Vast: the instance's OPEN_BUTTON_TOKEN)
    LLM_INSECURE    1 = do not check the TLS certificate (Vast uses a self-signed one)
    LLM_TIMEOUT     seconds per request, default 900 (a 31B dense model with thinking is slow)

The project runs on Gemma 4 rented on Vast.ai (docs/ke_hoach_excel.md, deploy/vast_gemma.md).

Thinking is asked for with `reasoning` = "low" | "medium" | "high". The model only switches thinking
on or off: "low" is off, "medium" and "high" are on, and with thinking on the model card's sampling is
used (at temperature 0 long thinking loops).

Answers are asked with `structured_outputs`, never `response_format` (bench/step2_gpt_oss.md).

Under the JSON grammar the model can fall into a loop that the grammar allows: endless whitespace
(it burned 16000 tokens, 9 min, on a holdout email) or an endless number. vLLM 0.32 takes
`disable_any_whitespace` only at server start (deploy/vast_gemma.md), not per request. Numbers it
cannot bound, so answers are streamed, a loop is cut as soon as it shows, and the call is made once
more with the model card's sampling.
"""

from __future__ import annotations

import functools
import json
import os
import re
import ssl
import time
import urllib.error
import urllib.request
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parent.parent / "llm.env"


def _env_file(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


_CONF = {**_env_file(ENV_FILE), **{k: v for k, v in os.environ.items() if k.startswith("LLM_")}}
BASE_URL = _CONF.get("LLM_BASE_URL", "").rstrip("/")
MODEL = _CONF.get("LLM_MODEL", "RedHatAI/gemma-4-31B-it-FP8-dynamic")
API_KEY = _CONF.get("LLM_API_KEY", "")
INSECURE = _CONF.get("LLM_INSECURE") == "1"
TIMEOUT = int(_CONF.get("LLM_TIMEOUT", "900"))
URL = f"{BASE_URL}/v1/chat/completions"

GEMMA = "gemma" in MODEL.lower()
GEMMA_THINKING = {"temperature": 1.0, "top_p": 0.95, "top_k": 64}  # Gemma 4 model card
RUNAWAY = re.compile(r"(\s{200}|\d{40})$")  # no JSON answer holds these; a grammar-allowed loop does


class ServerError(Exception):
    """The server refused the request; the message holds its answer."""


def _headers() -> dict:
    if not BASE_URL:
        raise ServerError("no LLM server: set LLM_BASE_URL in llm.env or the environment (see llm.env.example)")
    headers = {"Content-Type": "application/json"}
    if API_KEY:
        headers["Authorization"] = f"Bearer {API_KEY}"
    return headers


def _context() -> ssl.SSLContext | None:
    return ssl._create_unverified_context() if INSECURE else None


def _post(url: str, body: dict | None, timeout: int) -> dict:
    """POST `body` as JSON (GET when None) and return the JSON answer."""
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers=_headers())
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=_context()) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        raise ServerError(f"HTTP {e.code}: {e.read().decode(errors='replace')[:1000]}") from e


def _stream(body: dict, timeout: int) -> tuple[str, str, str, dict | None]:
    """Streams one chat call; stops reading when the answer runs away (finish_reason "runaway").
    Returns (content, reasoning, finish_reason, usage)."""
    body = {**body, "stream": True, "stream_options": {"include_usage": True}}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers=_headers())
    content, reasoning, finish, usage = [], [], None, None
    tail = ""
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=_context()) as resp:
            for line in resp:
                line = line.strip()
                if not line.startswith(b"data:") or line == b"data: [DONE]":
                    continue
                chunk = json.loads(line[5:])
                usage = chunk.get("usage") or usage
                for choice in chunk.get("choices") or []:
                    delta = choice.get("delta") or {}
                    reasoning.append(delta.get("reasoning_content") or delta.get("reasoning") or "")
                    piece = delta.get("content") or ""
                    content.append(piece)
                    tail = (tail + piece)[-300:]
                    finish = choice.get("finish_reason") or finish
                if RUNAWAY.search(tail):
                    finish = "runaway"
                    break  # closing the connection makes vLLM abort the request
    except urllib.error.HTTPError as e:
        raise ServerError(f"HTTP {e.code}: {e.read().decode(errors='replace')[:1000]}") from e
    return "".join(content), "".join(reasoning), finish, usage


def _thinking(body: dict, reasoning: str) -> dict:
    """Adds the model's own way of asking for thinking to a chat request."""
    think = reasoning != "low"
    body["chat_template_kwargs"] = {"enable_thinking": think}
    if think and GEMMA:
        body.update(GEMMA_THINKING)
    return body


def _parse(content: str, meta: dict) -> dict | None:
    """The JSON answer. Text before the first "{" (vLLM #50938: Gemma can write a few characters
    before its thinking tag, and they end up in the content) is kept in meta["preamble"], not dropped
    silently."""
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        pass
    start = content.find("{")
    if start > 0:
        try:
            answer, _ = json.JSONDecoder().raw_decode(content[start:])
            meta["preamble"] = content[:start][:500]
            return answer
        except json.JSONDecodeError:
            pass
    meta["raw"] = content[:2000]
    return None


@functools.lru_cache(maxsize=1)
def max_context() -> int:
    """The server's context window (vLLM's max_model_len for MODEL)."""
    for m in _post(f"{BASE_URL}/v1/models", None, 60)["data"]:
        if m["id"] == MODEL:
            return m["max_model_len"]
    raise ServerError(f"model {MODEL} is not served at {BASE_URL}")


def chat_json(system: str, user: str, schema: dict, max_tokens: int = 2000, reasoning: str = "low") -> tuple[dict | None, dict]:
    """One call that must return JSON matching `schema`. Returns (parsed or None, meta)."""
    return chat_json_messages([{"role": "system", "content": system}, {"role": "user", "content": user}],
                              schema, max_tokens, reasoning)


def chat_json_messages(messages: list[dict], schema: dict, max_tokens: int = 2000, reasoning: str = "low",
                       temperature: float = 0, timeout: int | None = None) -> tuple[dict | None, dict]:
    """Like chat_json, for a conversation of several turns (the tool loop)."""
    body = _thinking({
        "model": MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "structured_outputs": {"json": schema},
    }, reasoning)
    t0 = time.perf_counter()
    content, thought, finish, usage = _stream(body, timeout or TIMEOUT)
    meta = {"seconds": round(time.perf_counter() - t0, 2), "usage": usage, "finish_reason": finish, "reasoning": thought}
    answer = _parse(content, meta)
    if answer is None and finish in ("runaway", "length"):
        content, thought, finish, usage = _stream({**body, **GEMMA_THINKING}, timeout or TIMEOUT)
        meta = {"seconds": round(time.perf_counter() - t0, 2), "usage": usage, "finish_reason": finish, "reasoning": thought,
                "first_try": meta["finish_reason"]}
        answer = _parse(content, meta)
    return answer, meta


def count_tokens(text: str) -> int:
    """Tokens of plain text, by the server's own tokenizer."""
    return _post(f"{BASE_URL}/tokenize", {"model": MODEL, "prompt": text}, 60)["count"]
