#!/bin/bash
# export-to-public.sh — One-way sync: LIVE → PUBLIC
# Usage: bash scripts/export-to-public.sh
set -euo pipefail

LIVE=~/mekong-cli
PUBLIC=~/Downloads/mekong-cli-public

echo "=== Exporting LIVE → PUBLIC ==="

# 1. Commands (dedup: public wins if exists)
echo "[1/5] Syncing commands..."
rsync -av --ignore-existing $LIVE/.claude/commands/ $PUBLIC/.claude/commands/

# 2. Skills (dedup)
echo "[2/5] Syncing skills..."
rsync -av --ignore-existing $LIVE/.claude/skills/ $PUBLIC/.claude/skills/

# 3. Factory contracts (shared)
echo "[3/5] Syncing factory contracts..."
rsync -av $LIVE/factory/contracts/ $PUBLIC/factory/contracts/

# 4. .mekong/ schema (public gets empty template)
echo "[4/5] Syncing .mekong/ schema..."
rsync -av --ignore-existing $LIVE/.mekong/ $PUBLIC/.mekong/

# 5. Harness configs (LIVE is source of truth)
echo "[5/5] Syncing harness configs..."
cp $LIVE/.claude/settings.json $PUBLIC/.claude/settings.json
cp $LIVE/.claude/mcp.json $PUBLIC/.claude/mcp.json
cp -r $LIVE/.claude/output-styles $PUBLIC/.claude/output-styles
cp -r $LIVE/.claude/rules $PUBLIC/.claude/rules
cp $LIVE/AGENTS.md $PUBLIC/AGENTS.md
cp $LIVE/opencode.json $PUBLIC/opencode.json
rsync -av --delete $LIVE/.codex/ $PUBLIC/.codex/

echo "=== Export complete ==="
echo "Next: cd $PUBLIC && git add -A && git commit && git push"
