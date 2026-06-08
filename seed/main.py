"""Seed CEO -> Developer -> Tester pipeline."""

from __future__ import annotations

import sys

from seed.agents.ceo import CEOAgent
from seed.agents.developer import DeveloperAgent
from seed.agents.tester import TesterAgent
from seed.llm_client import get_llm_client


MAX_RETRIES = 2


def run(task: str) -> dict:
    llm = get_llm_client()
    if not llm.is_available():
        raise SystemExit(1)

    ceo = CEOAgent()
    dev = DeveloperAgent()
    tester = TesterAgent()

    plan_result = ceo.create_plan(task)
    plan = plan_result.get("plan", [])
    outputs: list[str] = []
    test_result = {"passed": False, "issues": ["not run"], "score": 0}

    for _ in range(MAX_RETRIES):
        outputs = dev.execute_plan(plan, task)
        test_result = tester.verify(task, outputs)
        if test_result.get("passed"):
            break
        issues = ", ".join(test_result.get("issues", []))
        plan = [*plan, f"Fix verification issues: {issues}"]

    return {"task": task, "plan": plan, "outputs": outputs, "test_result": test_result}


def main(argv: list[str] | None = None) -> None:
    args = argv if argv is not None else sys.argv[1:]
    task = " ".join(args)
    print(run(task))


if __name__ == "__main__":
    main()
