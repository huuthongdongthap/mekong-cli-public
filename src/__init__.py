"""Mekong - CEO Solo Agentic Harness Engineering Platform."""

from __future__ import annotations

import importlib
from typing import Any


def __getattr__(name: str) -> Any:
    """Resolve top-level subpackages for tooling that patches dotted paths."""
    if name == "api":
        return importlib.import_module("src.api")
    raise AttributeError(f"module 'src' has no attribute {name!r}")


__all__ = ["api"]
