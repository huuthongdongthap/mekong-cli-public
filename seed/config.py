"""Seed runtime configuration."""

from __future__ import annotations

import os


OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
LLM_MODEL = os.getenv("LLM_MODEL", "qwen2.5-coder")
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
LLM_TIMEOUT = int(os.getenv("LLM_TIMEOUT", "120"))

CHROMA_PATH = os.getenv("CHROMA_PATH", ".seed/chroma")
SQLITE_PATH = os.getenv("SQLITE_PATH", ".seed/seed.sqlite3")
OUTPUTS_DIR = os.getenv("OUTPUTS_DIR", ".seed/outputs")
