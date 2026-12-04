"""
Local LLM client — Ollama over HTTP (localhost only).

This is the ONLY place AuditPilot talks to a model. It never leaves the
machine: the endpoint is hardcoded to localhost. No API keys, no cloud.

Model preference order (first available wins):
  1. $OLLAMA_MODEL env var, if set and pulled
  2. llama3.1:8b   (best accuracy on GPU workstations)
  3. mistral:7b
  4. deepseek-r1:1.5b (low-RAM fallback — outputs <think> blocks, stripped here)
  5. whatever model is available first
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request

OLLAMA_URL = "http://localhost:11434"

_PREFERRED = ["llama3.1:8b", "mistral:7b", "deepseek-r1:1.5b"]

# cached per-process so the sidebar check doesn't re-hit on every rerun
_cached_model: str | None = None


def ollama_status() -> tuple[bool, str]:
    """Return (running, model_or_reason). Never raises."""
    try:
        with urllib.request.urlopen(f"{OLLAMA_URL}/api/tags", timeout=2) as r:
            tags = json.loads(r.read().decode("utf-8"))
        models = [m.get("name", "") for m in tags.get("models", [])]
        if not models:
            return True, "no models pulled — run: ollama pull llama3.1:8b"
        return True, _pick_model(models)
    except (urllib.error.URLError, OSError, json.JSONDecodeError):
        return False, "Ollama not running — start it or install from ollama.com"


def _pick_model(available: list[str]) -> str:
    global _cached_model
    env_model = os.getenv("OLLAMA_MODEL", "").strip()
    for want in ([env_model] if env_model else []) + _PREFERRED:
        for have in available:
            if have == want or have.split(":")[0] == want.split(":")[0]:
                _cached_model = have
                return have
    _cached_model = available[0]
    return available[0]


def generate(prompt: str, system: str = "", max_tokens: int = 1024, json_mode: bool = False) -> str:
    """
    One-shot generation, temperature 0, localhost only.
    Returns cleaned text ('' on any failure — caller must treat '' as
    'model unavailable', never fabricate).

    json_mode=True asks Ollama to constrain sampling to syntactically valid
    JSON (server-side grammar, not just a prompt instruction) — this is what
    actually fixes small reasoning models (deepseek-r1 etc.) emitting prose
    or an unclosed <think> block instead of the requested object.
    """
    running, model = ollama_status()
    if not running or " " in model:  # second clause: model slot holds an error message
        return ""

    payload = {
        "model": _cached_model or model,
        "prompt": prompt,
        "system": system,
        "stream": False,
        "options": {"temperature": 0, "num_predict": max_tokens},
    }
    if json_mode:
        payload["format"] = "json"
    body = json.dumps(payload).encode("utf-8")

    req = urllib.request.Request(
        f"{OLLAMA_URL}/api/generate",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            resp = json.loads(r.read().decode("utf-8"))
        return strip_think(resp.get("response", "")).strip()
    except (urllib.error.URLError, OSError, json.JSONDecodeError):
        return ""


def strip_think(text: str) -> str:
    """
    Remove deepseek-r1 style <think>...</think> reasoning blocks.
    Handles an unclosed <think> by dropping everything from it onward
    unless a closing tag exists later.
    """
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    # unclosed <think> at end → drop the tail
    if "<think>" in text:
        text = text.split("<think>")[0]
    return text


def strip_fences(text: str) -> str:
    """Remove markdown code fences around a JSON payload."""
    t = text.strip()
    if t.startswith("```"):
        parts = t.split("```")
        if len(parts) >= 2:
            t = parts[1]
        if t.startswith("json"):
            t = t[4:]
    return t.strip()
