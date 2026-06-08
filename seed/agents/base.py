"""Base seed agent."""

from __future__ import annotations

import json
import re
from typing import Any

from seed.llm_client import get_llm_client
from seed.memory import get_memory


class BaseAgent:
    def __init__(self, name: str, role_prompt: str) -> None:
        self.name = name
        self.role_prompt = role_prompt
        self.llm = get_llm_client()
        self.memory = get_memory()

    def _parse_response(self, response: str) -> dict[str, Any]:
        if not response:
            return {"text": response}
        try:
            parsed = json.loads(response)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass
        candidates = re.findall(r"```json\s*(\{.*?\})\s*```", response, flags=re.DOTALL)
        decoder = json.JSONDecoder()
        for index, char in enumerate(response):
            if char != "{":
                continue
            try:
                parsed, _ = decoder.raw_decode(response[index:])
                if isinstance(parsed, dict):
                    candidates.append(json.dumps(parsed))
            except json.JSONDecodeError:
                continue
        for candidate in reversed(candidates):
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                continue
        return {"text": response}

    def run(self, task: str, extra_context: str = "") -> str:
        recalled = self.memory.recall(self.name, task)
        recent = self.memory.get_recent(self.name)
        context = "\n".join(str(item.get("content", "")) for item in [*recalled, *recent])
        messages = [
            {"role": "system", "content": self.role_prompt},
            {"role": "user", "content": f"Task: {task}\nContext: {context}\n{extra_context}"},
        ]
        response = self.llm.chat(messages)
        self.memory.remember(self.name, response, {"task": task})
        return response
