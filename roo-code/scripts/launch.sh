#!/usr/bin/env bash
set -euo pipefail

# Roo Code Profile Launcher
# Launches VS Code with Roo Code using specified profile

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
ROO_CODE_DIR="$PROJECT_ROOT/roo-code"
CONFIGS_DIR="$ROO_CODE_DIR/configs"
PROFILES_DIR="$ROO_CODE_DIR/profiles"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1" >&2
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

# Show help
show_help() {
    cat <<EOF
${CYAN}Roo Code Profile Launcher${NC}

Usage: $0 [profile] [options]

${CYAN}Available Profiles:${NC}
  api-premium           Use premium API models (Claude + GPT-4)
  kimi-k2-free         Use Kimi K2 and free models
  hybrid-balanced      Mix premium planning with free execution
  cost-optimized       All free models for bulk operations
  emailgen-development EmailGen-specific development profile

${CYAN}Options:${NC}
  -h, --help           Show this help message
  -l, --list           List all available profiles
  -i, --info PROFILE   Show detailed profile information
  -c, --check          Check API key configuration
  -w, --workspace      Launch with EmailGen workspace

${CYAN}Examples:${NC}
  $0 kimi-k2-free                    # Launch with Kimi K2 profile
  $0 hybrid-balanced --workspace     # Launch with workspace
  $0 --list                          # List all profiles
  $0 --info api-premium              # Show profile details
  $0 --check                         # Verify API keys

${CYAN}Setup:${NC}
  1. Copy roo-code/configs/.env.example to .env
  2. Add your API keys to .env
  3. Run: $0 --check
  4. Launch: $0 kimi-k2-free

EOF
}

# List available profiles
list_profiles() {
    echo -e "${CYAN}Available Profiles:${NC}"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

    for profile in "$PROFILES_DIR"/*.json; do
        if [[ -f "$profile" ]]; then
            local filename=$(basename "$profile" .json)
            local name=$(jq -r '.name // "N/A"' "$profile")
            local cost=$(jq -r '.costLevel // "N/A"' "$profile")
            local desc=$(jq -r '.description // "N/A"' "$profile")

            printf "  ${GREEN}%-25s${NC} [%s]\n" "$filename" "$cost"
            printf "    %s\n" "$desc"
            echo ""
        fi
    done
}

# Show profile info
show_profile_info() {
    local profile_name="$1"
    local profile_file="$PROFILES_DIR/${profile_name}.json"

    if [[ ! -f "$profile_file" ]]; then
        log_error "Profile not found: $profile_name"
        return 1
    fi

    echo -e "${CYAN}Profile: $profile_name${NC}"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

    # Parse JSON with jq
    local name=$(jq -r '.name' "$profile_file")
    local description=$(jq -r '.description' "$profile_file")
    local cost_level=$(jq -r '.costLevel' "$profile_file")
    local use_case=$(jq -r '.useCase' "$profile_file")

    echo "Name:        $name"
    echo "Cost Level:  $cost_level"
    echo "Use Case:    $use_case"
    echo "Description: $description"
    echo ""

    echo -e "${CYAN}Mode Configuration:${NC}"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

    # Architect mode
    echo -e "${GREEN}Architect Mode:${NC}"
    jq -r '.architect | "  Provider: \(.provider)\n  Model:    \(.model)\n  Reason:   \(.reasoning)"' "$profile_file"
    echo ""

    # Code mode
    echo -e "${GREEN}Code Mode:${NC}"
    jq -r '.code | "  Provider: \(.provider)\n  Model:    \(.model)\n  Reason:   \(.reasoning)"' "$profile_file"
    echo ""

    # Act mode
    echo -e "${GREEN}Act Mode:${NC}"
    jq -r '.act | "  Provider: \(.provider)\n  Model:    \(.model)\n  Reason:   \(.reasoning)"' "$profile_file"
    echo ""
}

# Check API key configuration
check_api_keys() {
    local env_file="$CONFIGS_DIR/.env"

    if [[ ! -f "$env_file" ]]; then
        log_error ".env file not found at: $env_file"
        log_info "Copy .env.example to .env and add your API keys"
        return 1
    fi

    # Source the .env file
    set -a
    source "$env_file"
    set +a

    echo -e "${CYAN}API Key Configuration Check:${NC}"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

    # Check each key
    local keys=(
        "OPENAI_API_KEY:OpenAI (GPT-4):Premium"
        "ANTHROPIC_API_KEY:Anthropic (Claude):Premium"
        "GOOGLE_AI_API_KEY:Google (Gemini):Free"
        "OPENROUTER_API_KEY:OpenRouter (Multi):Free/Paid"
        "MOONSHOT_API_KEY:Moonshot (Kimi K2):Free"
        "GROQ_API_KEY:Groq (Llama):Free"
    )

    for key_info in "${keys[@]}"; do
        IFS=: read -r key_name key_desc key_type <<< "$key_info"
        local key_value="${!key_name:-}"

        if [[ -n "$key_value" ]]; then
            local masked_key="${key_value:0:8}...${key_value: -4}"
            echo -e "  ${GREEN}✓${NC} %-25s %-30s [%s]" "$key_desc" "$masked_key" "$key_type"
        else
            echo -e "  ${YELLOW}○${NC} %-25s %-30s [%s]" "$key_desc" "Not configured" "$key_type"
        fi
    done

    echo ""

    # Profile-specific recommendations
    echo -e "${CYAN}Profile Requirements:${NC}"
    echo "  api-premium:       OPENAI_API_KEY + ANTHROPIC_API_KEY"
    echo "  kimi-k2-free:      GOOGLE_AI_API_KEY + OPENROUTER_API_KEY"
    echo "  hybrid-balanced:   ANTHROPIC_API_KEY + OPENROUTER_API_KEY"
    echo "  cost-optimized:    GOOGLE_AI_API_KEY + OPENROUTER_API_KEY"
    echo ""
}

# Export profile configuration
export_profile_config() {
    local profile_name="$1"
    local profile_file="$PROFILES_DIR/${profile_name}.json"

    if [[ ! -f "$profile_file" ]]; then
        log_error "Profile not found: $profile_name"
        return 1
    fi

    # Load .env file
    local env_file="$CONFIGS_DIR/.env"
    if [[ -f "$env_file" ]]; then
        set -a
        source "$env_file"
        set +a
    fi

    # Export profile-specific environment variables
    export ROO_CODE_PROFILE="$profile_name"
    export ROO_CODE_PROFILE_FILE="$profile_file"

    log_success "Profile loaded: $profile_name"
}

# Launch VS Code with Roo Code
launch_vscode() {
    local profile_name="$1"
    local use_workspace="${2:-false}"

    # Export profile configuration
    export_profile_config "$profile_name" || return 1

    # Check if Roo Code extension is installed
    if ! code --list-extensions | grep -q "roocode.roocode"; then
        log_warning "Roo Code extension not detected"
        log_info "Install with: code --install-extension roocode.roocode"
        read -p "Continue anyway? (y/N): " -n 1 -r
        echo ""
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            return 1
        fi
    fi

    # Launch VS Code
    if [[ "$use_workspace" == "true" ]]; then
        local workspace_file="$PROJECT_ROOT/emailgen.code-workspace"
        if [[ -f "$workspace_file" ]]; then
            log_info "Launching VS Code with EmailGen workspace..."
            code "$workspace_file"
        else
            log_error "Workspace file not found: $workspace_file"
            return 1
        fi
    else
        log_info "Launching VS Code in project directory..."
        code "$PROJECT_ROOT"
    fi

    log_success "VS Code launched with profile: $profile_name"
    log_info "Open Roo Code sidebar and start coding!"

    # Show quick tips
    echo ""
    echo -e "${CYAN}Quick Tips:${NC}"
    echo "  • Open Roo Code from sidebar (kangaroo icon)"
    echo "  • Current profile: $profile_name"
    echo "  • Check profile details: ./launch.sh --info $profile_name"
    echo "  • Switch profiles: Close and relaunch with different profile"
}

# Main execution
main() {
    # Check if jq is installed
    if ! command -v jq &> /dev/null; then
        log_error "jq is required but not installed"
        log_info "Install with: brew install jq (macOS) or apt-get install jq (Linux)"
        exit 1
    fi

    # Parse arguments
    local profile=""
    local use_workspace=false

    while [[ $# -gt 0 ]]; do
        case "$1" in
            -h|--help)
                show_help
                exit 0
                ;;
            -l|--list)
                list_profiles
                exit 0
                ;;
            -i|--info)
                if [[ -n "${2:-}" ]]; then
                    show_profile_info "$2"
                    exit 0
                else
                    log_error "Profile name required for --info"
                    exit 1
                fi
                ;;
            -c|--check)
                check_api_keys
                exit 0
                ;;
            -w|--workspace)
                use_workspace=true
                shift
                ;;
            *)
                profile="$1"
                shift
                ;;
        esac
    done

    # If no profile specified, show help
    if [[ -z "$profile" ]]; then
        show_help
        exit 1
    fi

    # Launch with specified profile
    launch_vscode "$profile" "$use_workspace"
}

# Run main
main "$@"