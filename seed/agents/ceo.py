"""CEO seed agent."""

from __future__ import annotations

from seed.agents.base import BaseAgent


class CEOAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("ceo", "You are the CEO agent. Return JSON plans.")

    def create_plan(self, task: str) -> dict:
        raw = self.run(f"Create an implementation plan for: {task}")
        parsed = self._parse_response(raw)
        if "plan" not in parsed:
            return {"plan": [raw], "assigned_to": "developer"}
        parsed.setdefault("assigned_to", "developer")
        return parsed
