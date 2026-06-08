# Idea Autopilot

## Description

Autonomous Plan→Execute→Verify→Reflect loop driven by Mekong's universal LLM
client (auto-detects local DeepSeek via Ollama, DeepSeek cloud, or any
OpenAI-compat endpoint) with up to 1M-token context. Implements the full
"`/idea` once, autopilot ships code" promise: type the idea, the loop reads
the repo index, plans tasks, writes/edits files, runs typecheck/tests,
checkpoints with claudekit, reflects on failures, and iterates until the
LLM emits `DONE` or the safety budget is exhausted.

Works in a git worktree by default so the main repo is never mutated.

## When to Use

Trigger when the user wants:
- An idea coded end-to-end without typing each step
- Code generation that respects Mekong's command/skill conventions
- Long-running autonomous loops (> 5 minutes) that should not require
  human prompting at each step
- Hand-off after `/idea` blueprint generation (Phase 7 in the existing
  `/idea` slash command)

Do **not** trigger for tactical single-file edits — those are simpler with
direct `Read` / `Edit` calls. Do **not** trigger when the founder is
unsure about the idea — the autopilot is autonomous and will not stop to
ask for clarification.

## Implementation

- Orchestrator: `mekong/orchestrator/idea_loop.py` (PEV+R loop)
- Context manager: `mekong/orchestrator/context_manager.py` (1M window
  hygiene — repo index, lazy file inclusion, compaction at 600k)
- Safety: `mekong/orchestrator/safety.py` (iter / token / MCU caps,
  cooperative abort on SIGINT)
- Tools: `mekong/orchestrator/tools.py` (READ/LS/WRITE/EDIT/BASH/GIT/TEST/
  TYPECHECK/CHECKPOINT/DONE/ABORT — bash safelist, public-repo boundary
  enforcement)
- CLI surface: `cli/commands/idea.py` (`mekong idea run|list|show|kill`)
- Slash command: `.claude/commands/idea.md` (existing 25-step blueprint
  generator with Phase 7 hand-off to `mekong idea run`)
- Setup: `scripts/idea-init.sh` (installs claudekit, configures hooks,
  pulls DeepSeek model if Ollama is local)

## Dependencies

- Python: `typer`, `rich` (already in `requirements.txt`)
- Node: `claudekit` (added to `package.json`)
- LLM: any OpenAI-compat endpoint via `LLM_BASE_URL` / `LLM_API_KEY` /
  `LLM_MODEL`. Tested with:
  - `LLM_BASE_URL=http://localhost:11434/v1` + `LLM_MODEL=deepseek-v3`
    (Ollama local)
  - `LLM_BASE_URL=https://api.deepseek.com/v1` + DEEPSEEK_API_KEY
  - `LLM_BASE_URL=https://openrouter.ai/api/v1` + OpenRouter
- Optional: `claudekit checkpoint` CLI for atomic git checkpoints

## Quick smoke test

```bash
# from repo root, after `bash scripts/idea-init.sh`
mekong idea run "add a /hello echo command that prints to stdout" \
  --max-iter 4 --dry-run -y
```

The dry run prints the plan + tool calls without writing any files.
