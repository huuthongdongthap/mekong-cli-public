#!/bin/bash
# Data Residency Check — verifies no data leaves local Mac
# Run before each migration phase: bash scripts/check-data-residency.sh
# Exit 0 = safe, Exit 1 = leak detected

set -eo pipefail

BLOCKED_DOMAINS=(
    "api.mekong.dev"
    "api.cashclaw.cc"
    "posthog.m1max.cashclaw.cc"
    "api.polar.sh"
    "api.openai.com"
    "api.anthropic.com"
    "marketplace.mekong.dev"
)

LEAKS=0

echo "=== Data Residency Check ==="
echo ""

# Resolve script directory (repo root)
SCRIPT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

# 1. Check for blocked env vars in current shell
echo "[1] Checking env vars..."
check_env() {
    local var="$1"
    local val
    val=$(printenv "$var" 2>/dev/null || true)
    if [ -n "$val" ]; then
        echo "  🚨 $var is set (should be empty for local-only mode)"
        LEAKS=$((LEAKS + 1))
    fi
}
check_env DATABASE_URL
check_env REDIS_URL
check_env POLAR_API_KEY
check_env OPENAI_API_KEY
check_env ANTHROPIC_API_KEY
check_env DASHSCOPE_API_KEY
check_env RAAS_GATEWAY_URL
check_env TELEMETRY_BACKEND_URL
check_env POSTHOG_API_KEY
check_env SIGNALS_POSTHOG_ENABLED
echo "  Done."

# 2. Check .env files for cloud configs
echo "[2] Checking .env files..."
for envfile in "$SCRIPT_DIR"/.env "$SCRIPT_DIR"/.env.local "$SCRIPT_DIR"/.env.production; do
    [ -f "$envfile" ] || continue
    bname=$(basename "$envfile")
    for var in DATABASE_URL REDIS_URL RAAS_GATEWAY_URL TELEMETRY_BACKEND_URL; do
        if grep -qE "^${var}=" "$envfile" 2>/dev/null; then
            val=$(grep -E "^${var}=" "$envfile" | head -1 | cut -d= -f2- | tr -d '"' | tr -d "'")
            if [ -n "$val" ] && [[ "$val" != http://localhost* ]] && [[ "$val" != redis://localhost* ]] && [[ "$val" != "" ]]; then
                echo "  🚨 $bname: $var=$val"
                LEAKS=$((LEAKS + 1))
            fi
        fi
    done
done
echo "  Done."

# 3. Check network connections (requires sudo, skip if unavailable)
echo "[3] Checking active network connections..."
if command -v sudo &>/dev/null && sudo -n true 2>/dev/null; then
    for domain in "${BLOCKED_DOMAINS[@]}"; do
        if sudo lsof -i 2>/dev/null | grep -q "$domain"; then
            echo "  🚨 Active connection to $domain detected!"
            LEAKS=$((LEAKS + 1))
        fi
    done
else
    echo "  ⚠️  Skipped (sudo required)"
fi
echo "  Done."

# 4. Verify .mekong/ is gitignored
echo "[4] Checking .gitignore..."
if [ -f "$SCRIPT_DIR/.gitignore" ] && grep -q "^\.mekong/" "$SCRIPT_DIR/.gitignore" 2>/dev/null; then
    echo "  ✅ .mekong/ is gitignored"
else
    echo "  🚨 .mekong/ NOT in .gitignore!"
    LEAKS=$((LEAKS + 1))
fi
echo "  Done."

# 5. Verify data residency patches in source
echo "[5] Checking source code patches..."
PATCHES_OK=true

# Check mem0_client.py uses huggingface (not openai)
if [ -f "$SCRIPT_DIR/packages/memory/mem0_client.py" ]; then
    if grep -q '"provider": "openai"' "$SCRIPT_DIR/packages/memory/mem0_client.py" 2>/dev/null; then
        echo "  🚨 mem0_client.py still uses OpenAI embedder!"
        PATCHES_OK=false
        LEAKS=$((LEAKS + 1))
    fi
fi

# Check telemetry_reporter.py has local-only default
if [ -f "$SCRIPT_DIR/src/core/telemetry_reporter.py" ]; then
    if grep -q 'RAAS_GATEWAY_URL.*api.cashclaw.cc' "$SCRIPT_DIR/src/core/telemetry_reporter.py" 2>/dev/null; then
        echo "  🚨 telemetry_reporter.py still defaults to cashclaw.cc!"
        PATCHES_OK=false
        LEAKS=$((LEAKS + 1))
    fi
fi

# Check telemetry_uploader.py has local-only default
if [ -f "$SCRIPT_DIR/src/core/telemetry_uploader.py" ]; then
    if grep -q 'api.mekong.dev' "$SCRIPT_DIR/src/core/telemetry_uploader.py" 2>/dev/null; then
        echo "  🚨 telemetry_uploader.py still defaults to api.mekong.dev!"
        PATCHES_OK=false
        LEAKS=$((LEAKS + 1))
    fi
fi

# Check zalo-parser D1 is commented out
if [ -f "$SCRIPT_DIR/packages/zalo-parser/wrangler.toml" ]; then
    if grep -q '^\[\[d1_databases\]\]' "$SCRIPT_DIR/packages/zalo-parser/wrangler.toml" 2>/dev/null; then
        echo "  🚨 zalo-parser D1 binding is still active!"
        PATCHES_OK=false
        LEAKS=$((LEAKS + 1))
    fi
fi

if [ "$PATCHES_OK" = true ]; then
    echo "  ✅ All data residency patches applied"
fi
echo "  Done."

# Summary
echo ""
echo "=== Summary ==="
if [ "$LEAKS" -eq 0 ]; then
    echo "✅ All data stays local. Safe to proceed."
    exit 0
else
    echo "🚨 $LEAKS data leak(s) detected! Fix before proceeding."
    exit 1
fi
