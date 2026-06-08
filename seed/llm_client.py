"""Small Ollama-compatible LLM client for seed agents."""

from __future__ import annotations

import json
import urllib.request
from typing import Any


def _post_json(url: str, payload: dict[str, Any], timeout: int = 30) -> dict[str, Any]:
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode() or "{}")


def _get_json(url: str, timeout: int = 5) -> dict[str, Any]:
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return json.loads(resp.read().decode() or "{}")


class LLMClient:
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "qwen2.5-coder") -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model

    def chat(self, messages: list[dict[str, str]]) -> str:
        try:
            payload = {"model": self.model, "messages": messages, "stream": False}
            response = _post_json(f"{self.base_url}/api/chat", payload)
            return str(response.get("message", {}).get("content", ""))
        except Exception:
            return ""

    def embed(self, text: str) -> list[float]:
        try:
            response = _post_json(f"{self.base_url}/api/embeddings", {"model": self.model, "prompt": text})
            embedding = response.get("embedding", [])
            return [float(v) for v in embedding]
        except Exception:
            return []

    def is_available(self) -> bool:
        try:
            _get_json(f"{self.base_url}/api/tags")
            return True
        except Exception:
            return False


_CLIENT: LLMClient | None = None


def get_llm_client() -> LLMClient:
    global _CLIENT
    if _CLIENT is None:
        _CLIENT = LLMClient()
    return _CLIENT
