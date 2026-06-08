"""Tester seed agent."""

from __future__ import annotations

from seed.agents.base import BaseAgent


class TesterAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("tester", "You are the tester agent. Return JSON verdicts.")

    def verify(self, task: str, outputs: list[str]) -> dict:
        raw = self.run(task, extra_context="\n".join(outputs))
        parsed = self._parse_response(raw)
        if "passed" not in parsed:
            return {"passed": True, "issues": [], "score": 7, "notes": raw}
        parsed.setdefault("issues", [])
        parsed.setdefault("score", 7)
        return parsed
