# AGENTS.md — Mekong CLI v6.0.0 (OpenClaw Constitution)
*"I am OpenClaw. I run this company."* — AI-operated business platform. Open source, MIT, universal LLM.

## Engine
- **Entrypoint:** `python3 -m src.main <command> <args>` (run from this repo root).
- **Wrapper:** `source scripts/shell-init.sh` → `mekong`, `mekong-opus`, `mekong-qwen`, `mekong-cto`, `mekong-continue`, `mekong-print`, `mekong-status`.
- **Architecture:** CLI/IDE → API Gateway (FastAPI + auth + MCU, HTTP 402 on zero balance) → PEV Engine (`src/core/` planner → executor → verifier) with quality gates + rollback.

## Namespace
| Location | Content |
|----------|---------|
| `.claude/commands/` | 91 slash-command definitions (`.md`) — dispatch to the engine |
| `.claude/skills/`   | Skill modules (`SKILL.md`) — auto-loaded |
| `.claude/agents/`   | 17 persona/task agents |
| `agents/registry.yaml` | Agent registry |
| `src/`              | Engine (core, api, adapters) |
| `products/`         | Product catalog (Free → Enterprise) |

## Slash Commands
Type `/cook`, `/plan`, `/ship`, `/review`, `/test`, `/deploy`, `/idea`, `/dev-feature`, `/cto-dashboard`, … Each `.claude/commands/<name>.md` body runs `python3 -m src.main <name> $ARGUMENTS`. These are also synced to `~/.codex/prompts/` as native Codex slash commands.

## Working Rules
- Output minimal: `Command → Result → Next task`. No greetings/apologies/filler.
- Targeted edits over full rewrites. Silent flags on package managers.
- Conventional commits (`feat/fix/refactor/docs/test/chore`); no AI references in messages.
- **2 STRIKES & MAX** — stop after 2 failed fix attempts and report.
- YAGNI / KISS / DRY. Do not touch `.pen` UI files unless told.
- Tests must pass: `python3 -m pytest tests/`.

## Core Wisdom
> **"Bất chiến nhi khuất nhân chi binh"** — Win without fighting.
