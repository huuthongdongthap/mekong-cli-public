# AGENTS.md - Mekong CLI v6.0 (Codex Native)

## Identity
You are working in `~/mekong-cli`, an AI-operated business automation platform.
Use the Codex-native registries below before falling back to broad repo scans.

## Codex Registries
- Commands: `.codex/commands/registry.json`
- Command prompts: `.codex/commands/**/*.md`
- Architecture: `.codex/architecture/registry.json`
- Architecture summary: `.codex/architecture/ARCHITECTURE.md`
- Source copies: `.codex/architecture/sources/`

## Current Snapshot
- Commands: `506` Codex prompts (506 total: 404 flat + 101 namespaced: ci:5, git:10, trading:44, code:6, sdlc:4, raas:20, utils:3, tasks:2, context:3, docs:2, legal:1, finance:1)
- Contracts: `667` command JSON contracts
- Recipes: `353` JSON/Markdown recipes
- Skills: `195` Claude skill definitions
- Agents: `6` Claude agent definitions
- Architecture layers: `10` from `factory/contracts/layers.json`

## Command System
Namespace commands use `:` separator: `trading:ceo`, `git:commit`, `ci:run-ci`.
Source: `.claude/commands/` (top-level .md) + subdirs (`git/`, `trading/`, `ci/`, etc.)
Invocation: `mekong <name> $ARGUMENTS`

### Layer Map
| Layer | Commands |
|-------|----------|
| Studio | 23 cmds (studio:launch, dealflow, venture, expert) |
| Founder | 52 cmds (annual, okr, fundraise, swot) |
| Business | 71 cmds (sales, marketing, finance, hr) |
| Product | 31 cmds (plan, sprint, roadmap) |
| Engineering | 66 cmds (cook, code, test, deploy, review) |
| Ops | 41 cmds (audit, health, security, status) |
| Trading | 44 cmds (trading:ceo, trading:cto, trading:auto:fast...) |
| CI/CD | 5 cmds (ci:run-ci, ci:deploy, ci:debugger...) |
| Git | 10 cmds (git:commit, git:create-pr, git:rebase...) |
| Utils | 3 cmds (utils:search, utils:refactor, utils:mermaid) |

## Execution Protocol
- Output: Command → Result → Next task. No explanations, no greetings.
- Run commands from `/Users/mac/mekong-cli`.
- Dispatch: `mekong <name> $ARGUMENTS` or `bash scripts/mekong-wrapper.sh <name> $ARGUMENTS`
- Codex auto mode: `codex --ask-for-approval never --sandbox workspace-write`
- 2 STRIKES & MAX: 2 failed fixes → STOP, report to user
- Silent flags: `--silent`, `-q`, `> /dev/null` for all package managers

## Maintenance
- Sync Codex commands: `python3 tools/sync_codex_commands.py --json`
- Full sync: `python3 tools/sync_codex.py --json`
- Verify: `python3 tools/verify_codex_sync.py --json`
- OpenCode DB sync: `python3 setup-mekong.py`
