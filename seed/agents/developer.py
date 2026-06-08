"""Developer seed agent."""

from __future__ import annotations

from pathlib import Path

from seed.agents.base import BaseAgent


OUTPUTS_DIR = "outputs"


class DeveloperAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__("developer", "You are the developer agent. Return JSON outputs.")

    def execute_plan(self, plan: list[str], task: str) -> list[str]:
        raw = self.run(task, extra_context="\n".join(plan))
        parsed = self._parse_response(raw)
        if "file_path" in parsed and "content" in parsed:
            out_dir = Path(OUTPUTS_DIR)
            out_dir.mkdir(parents=True, exist_ok=True)
            path = out_dir / Path(str(parsed["file_path"])).name
            path.write_text(str(parsed["content"]))
            return [str(path)]
        if "text" in parsed:
            return [str(parsed["text"])]
        return [raw]
