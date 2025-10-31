#!/usr/bin/env bash
set -euo pipefail

# Show Current Roo Code Configuration

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
ROO_CODE_DIR="$PROJECT_ROOT/roo-code"
CONFIGS_DIR="$ROO_CODE_DIR/configs"

# Colors
CYAN='\033[0;36m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${CYAN}╔════════════════════════════════════════════════╗${NC}"
echo -e "${CYAN}║     Roo Code Configuration Status             ║${NC}"
echo -e "${CYAN}╚════════════════════════════════════════════════╝${NC}"
echo ""

# Check active profile
if [[ -n "${ROO_CODE_PROFILE:-}" ]]; then
    echo -e "${GREEN}Active Profile:${NC} $ROO_CODE_PROFILE"
    echo ""
else
    echo -e "${YELLOW}No active profile${NC}"
    echo "Launch with: ./roo-code/scripts/launch.sh [profile]"
    echo ""
fi

# Check .env file
env_file="$CONFIGS_DIR/.env"
if [[ -f "$env_file" ]]; then
    echo -e "${GREEN}Configuration file:${NC} Found"

    # Count configured keys
    set -a
    source "$env_file"
    set +a

    local configured=0
    local total=6

    [[ -n "${OPENAI_API_KEY:-}" ]] && ((configured++))
    [[ -n "${ANTHROPIC_API_KEY:-}" ]] && ((configured++))
    [[ -n "${GOOGLE_AI_API_KEY:-}" ]] && ((configured++))
    [[ -n "${OPENROUTER_API_KEY:-}" ]] && ((configured++))
    [[ -n "${MOONSHOT_API_KEY:-}" ]] && ((configured++))
    [[ -n "${GROQ_API_KEY:-}" ]] && ((configured++))

    echo -e "${GREEN}API Keys configured:${NC} $configured/$total"
else
    echo -e "${YELLOW}Configuration file:${NC} Not found"
    echo "Create .env from template: cp roo-code/configs/.env.example roo-code/configs/.env"
fi

echo ""

# Show available profiles
echo -e "${CYAN}Available Profiles:${NC}"
for profile in "$ROO_CODE_DIR/profiles"/*.json; do
    if [[ -f "$profile" ]]; then
        filename=$(basename "$profile" .json)
        cost=$(jq -r '.costLevel // "N/A"' "$profile")
        echo "  • $filename [$cost]"
    fi
done

echo ""
echo "Run './roo-code/scripts/launch.sh --help' for more options"