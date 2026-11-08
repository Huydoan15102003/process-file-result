"""Checks a new LLM server before real runs: is it reachable, which model, how much context,
and does one small JSON call work with thinking on. One call to the model, nothing more.

    .venv/bin/python -m llm.check [--no-call]      (server and token from llm.env, see llm.env.example)
"""

from __future__ import annotations

import sys

import llm

SCHEMA = {"type": "object", "properties": {"total": {"type": "integer"}, "note": {"type": "string"}},
          "required": ["total", "note"], "additionalProperties": False}


def main(call: bool) -> None:
    print(f"config   {llm.ENV_FILE if llm.ENV_FILE.exists() else 'environment only (no llm.env)'}, timeout {llm.TIMEOUT}s")
    print(f"server   {llm.BASE_URL}  (auth {'yes' if llm.API_KEY else 'no'}, TLS check {'off' if llm.INSECURE else 'on'})")
    print(f"model    {llm.MODEL}  ({'Gemma' if llm.GEMMA else 'other'}, thinking switch)")
    print(f"context  {llm.max_context()} tokens")
    print(f"tokenize {llm.count_tokens('見積書を作成してください。')} tokens for a 13-character Japanese sentence")
    if not call:
        return
    answer, meta = llm.chat_json(
        "Answer in JSON.", "3台×12,000円と設置費5,000円の合計はいくら？ noteは日本語で一文。", SCHEMA,
        max_tokens=4000, reasoning="medium")
    usage = meta.get("usage") or {}
    out = usage.get("completion_tokens") or 0
    print(f"answer   {answer}  (expected total 41000)")
    print(f"finish   {meta['finish_reason']}, {out} tokens in {meta['seconds']}s"
          f" = {out / meta['seconds']:.0f} tokens/s, thinking {len(meta.get('reasoning') or '')} chars")
    if meta.get("preamble"):
        print(f"preamble {meta['preamble']!r}  (text before the JSON, vLLM #50938)")
    if answer is None:
        print(f"raw      {meta.get('raw')}")


if __name__ == "__main__":
    try:
        main("--no-call" not in sys.argv[1:])
    except llm.ServerError as e:
        sys.exit(f"ERROR {e}")
