#!/usr/bin/env bash
set -euo pipefail

# EmailGen Master Control Script
# Centralized management for all email provider automation

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROVIDERS_DIR="${SCRIPT_DIR}/providers"
VPN_DIR="${SCRIPT_DIR}/VPNs"
LOGS_DIR="${SCRIPT_DIR}/logs"
BACKUPS_DIR="${SCRIPT_DIR}/backups"
STATE_FILE="${SCRIPT_DIR}/.emailgen_state"
CONFIG_FILE="${SCRIPT_DIR}/.emailgen_config"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
MAGENTA='\033[0;35m'
CYAN='\033[0;36m'
WHITE='\033[1;37m'
NC='\033[0m'

# State variables
CURRENT_SESSION=""
VPN_ACTIVE=false
DOCKER_RUNNING=false

# Providers list
PROVIDERS=(protonmail atomicmail tmail guerrillamail mailinator)

# Functions
print_banner() {
    echo -e "${CYAN}"
    echo "╔════════════════════════════════════════════╗"
    echo "║           EmailGen Control Center          ║"
    echo "║      Automated Email Provider Testing      ║"
    echo "╚════════════════════════════════════════════╝"
    echo -e "${NC}"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1" >&2
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

# Initialize directories and files
init_environment() {
    mkdir -p "$LOGS_DIR" "$BACKUPS_DIR"

    # Create state file if not exists
    if [[ ! -f "$STATE_FILE" ]]; then
        cat > "$STATE_FILE" <<EOF
{
  "session_id": "",
  "vpn_connected": false,
  "last_provider_run": "",
  "last_run_time": "",
  "total_runs": 0,
  "successful_runs": 0,
  "failed_runs": 0
}
EOF
    fi

    # Create config file if not exists
    if [[ ! -f "$CONFIG_FILE" ]]; then
        cat > "$CONFIG_FILE" <<EOF
# EmailGen Configuration
ENABLE_VPN=false
VPN_CONFIG=dark_dog.conf.ini
AUTO_BACKUP=true
BACKUP_RETENTION_DAYS=7
LOG_LEVEL=INFO
PARALLEL_EXECUTION=false
MAX_RETRIES=3
RETRY_DELAY=30
HEADLESS=true
VERIFICATION_TIMEOUT=600
EOF
    fi
}

# Load configuration
load_config() {
    if [[ -f "$CONFIG_FILE" ]]; then
        source "$CONFIG_FILE"
    fi
}

# Save state
save_state() {
    local key="$1"
    local value="$2"

    # Update state file using a temp file for atomic write
    local temp_file=$(mktemp)
    if command -v jq &> /dev/null; then
        jq ".${key} = \"${value}\"" "$STATE_FILE" > "$temp_file"
        mv "$temp_file" "$STATE_FILE"
    else
        # Fallback to sed if jq not available
        sed -i.bak "s/\"${key}\": \".*\"/\"${key}\": \"${value}\"/" "$STATE_FILE"
    fi
}

# Get state
get_state() {
    local key="$1"
    if command -v jq &> /dev/null; then
        jq -r ".${key}" "$STATE_FILE"
    else
        grep "\"${key}\":" "$STATE_FILE" | sed 's/.*: "\(.*\)".*/\1/'
    fi
}

# Check Docker status
check_docker() {
    if docker info &>/dev/null; then
        DOCKER_RUNNING=true
        print_success "Docker daemon is running"
        return 0
    else
        DOCKER_RUNNING=false
        print_warning "Docker daemon is not running"
        return 1
    fi
}

# Start Docker (macOS)
start_docker() {
    print_info "Starting Docker daemon..."

    if [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        if command -v docker &> /dev/null; then
            open -a Docker

            # Wait for Docker to start
            local max_wait=30
            local count=0
            while ! docker info &>/dev/null && [[ $count -lt $max_wait ]]; do
                echo -n "."
                sleep 1
                ((count++))
            done
            echo ""

            if docker info &>/dev/null; then
                print_success "Docker started successfully"
                DOCKER_RUNNING=true
            else
                print_error "Docker failed to start within ${max_wait} seconds"
                return 1
            fi
        else
            print_error "Docker Desktop not found. Please install Docker Desktop for Mac"
            return 1
        fi
    else
        print_warning "Auto-start not supported on this OS. Please start Docker manually"
        return 1
    fi
}

# VPN Management
vpn_status() {
    if [[ -f "${VPN_DIR}/run.sh" ]]; then
        sudo "${VPN_DIR}/run.sh" status
    else
        print_error "VPN script not found"
        return 1
    fi
}

vpn_connect() {
    if [[ "$ENABLE_VPN" != "true" ]]; then
        print_info "VPN disabled in configuration"
        return 0
    fi

    print_info "Connecting to VPN..."
    if sudo "${VPN_DIR}/run.sh" start; then
        save_state "vpn_connected" "true"
        VPN_ACTIVE=true
        print_success "VPN connected"
    else
        print_error "Failed to connect VPN"
        return 1
    fi
}

vpn_disconnect() {
    if [[ "$VPN_ACTIVE" == "true" ]] || [[ "$(get_state vpn_connected)" == "true" ]]; then
        print_info "Disconnecting VPN..."
        sudo "${VPN_DIR}/run.sh" stop
        save_state "vpn_connected" "false"
        VPN_ACTIVE=false
        print_success "VPN disconnected"
    fi
}

# Provider Management
list_providers() {
    echo -e "${CYAN}Available Email Providers:${NC}"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━"

    for provider in "${PROVIDERS[@]}"; do
        local status="${GREEN}✓${NC}"
        local type="unknown"
        local last_run="-"

        # Check if provider directory exists
        if [[ ! -d "${PROVIDERS_DIR}/${provider}" ]]; then
            status="${RED}✗${NC}"
        fi

        # Get provider type from result.json
        if [[ -f "${PROVIDERS_DIR}/${provider}/result.json" ]]; then
            if command -v jq &> /dev/null; then
                type=$(jq -r '.type // "unknown"' "${PROVIDERS_DIR}/${provider}/result.json")
                last_run=$(jq -r '.created_at // "-"' "${PROVIDERS_DIR}/${provider}/result.json" | cut -d'T' -f1)
            fi
        fi

        printf "  ${status} %-15s [%-12s] Last: %s\n" "$provider" "$type" "$last_run"
    done
    echo ""
}

# Run single provider
run_provider() {
    local provider="$1"
    local run_id="${2:-$(date +%Y%m%d_%H%M%S)}"

    if [[ ! -d "${PROVIDERS_DIR}/${provider}" ]]; then
        print_error "Provider '${provider}' not found"
        return 1
    fi

    print_info "Running provider: ${provider} (Run ID: ${run_id})"

    # Create log file
    local log_file="${LOGS_DIR}/${provider}_${run_id}.log"

    # Change to provider directory
    cd "${PROVIDERS_DIR}/${provider}"

    # Check for .env file
    if [[ ! -f .env ]] && [[ -f .env.example ]]; then
        print_warning "Creating .env from .env.example"
        cp .env.example .env
    fi

    # Set environment variables
    export RUN_ID="$run_id"
    export HEADLESS="${HEADLESS:-true}"
    export VERIFICATION_TIMEOUT="${VERIFICATION_TIMEOUT:-600}"

    # Run the provider
    if [[ -x ./run.sh ]]; then
        print_info "Executing ${provider}..."
        if ./run.sh 2>&1 | tee "$log_file"; then
            print_success "Provider ${provider} completed successfully"
            save_state "last_provider_run" "$provider"
            save_state "last_run_time" "$(date -Iseconds)"

            # Update success count
            local successful_runs=$(get_state successful_runs)
            save_state "successful_runs" $((successful_runs + 1))

            # Backup artifacts if enabled
            if [[ "$AUTO_BACKUP" == "true" ]]; then
                backup_artifacts "$provider" "$run_id"
            fi

            return 0
        else
            print_error "Provider ${provider} failed"

            # Update failed count
            local failed_runs=$(get_state failed_runs)
            save_state "failed_runs" $((failed_runs + 1))

            return 1
        fi
    else
        print_error "run.sh not found or not executable for ${provider}"
        return 1
    fi
}

# Run all providers
run_all_providers() {
    local run_id="$(date +%Y%m%d_%H%M%S)"
    local failed_providers=()

    print_info "Running all providers with Run ID: ${run_id}"
    echo ""

    for provider in "${PROVIDERS[@]}"; do
        echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
        echo -e "${CYAN}Provider: ${provider}${NC}"
        echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

        if ! run_provider "$provider" "$run_id"; then
            failed_providers+=("$provider")
        fi

        echo ""

        # Add delay between providers if configured
        if [[ -n "${PROVIDER_DELAY:-}" ]]; then
            print_info "Waiting ${PROVIDER_DELAY} seconds before next provider..."
            sleep "${PROVIDER_DELAY}"
        fi
    done

    # Summary
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${CYAN}Execution Summary${NC}"
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

    local total=${#PROVIDERS[@]}
    local failed=${#failed_providers[@]}
    local succeeded=$((total - failed))

    echo "Total providers: ${total}"
    echo -e "Succeeded: ${GREEN}${succeeded}${NC}"
    echo -e "Failed: ${RED}${failed}${NC}"

    if [[ ${failed} -gt 0 ]]; then
        echo -e "${RED}Failed providers: ${failed_providers[*]}${NC}"
    fi

    # Update total runs
    local total_runs=$(get_state total_runs)
    save_state "total_runs" $((total_runs + 1))
}

# Backup artifacts
backup_artifacts() {
    local provider="$1"
    local run_id="$2"
    local backup_dir="${BACKUPS_DIR}/${run_id}"

    print_info "Backing up artifacts for ${provider}..."

    mkdir -p "${backup_dir}/${provider}"

    # Copy artifacts
    if [[ -d "${PROVIDERS_DIR}/${provider}/artifacts" ]]; then
        cp -r "${PROVIDERS_DIR}/${provider}/artifacts" "${backup_dir}/${provider}/"
    fi

    # Copy result.json
    if [[ -f "${PROVIDERS_DIR}/${provider}/result.json" ]]; then
        cp "${PROVIDERS_DIR}/${provider}/result.json" "${backup_dir}/${provider}/"
    fi

    # Compress backup
    tar -czf "${backup_dir}.tar.gz" -C "${BACKUPS_DIR}" "${run_id}"
    rm -rf "${backup_dir}"

    print_success "Backup created: ${backup_dir}.tar.gz"

    # Clean old backups if retention is set
    if [[ -n "${BACKUP_RETENTION_DAYS:-}" ]]; then
        find "${BACKUPS_DIR}" -name "*.tar.gz" -mtime +"${BACKUP_RETENTION_DAYS}" -delete
    fi
}

# Health check
health_check() {
    echo -e "${CYAN}System Health Check${NC}"
    echo "━━━━━━━━━━━━━━━━━━━━━"

    # Docker check
    echo -n "Docker: "
    if check_docker &>/dev/null; then
        echo -e "${GREEN}✓ Running${NC}"
    else
        echo -e "${RED}✗ Not running${NC}"
    fi

    # VPN check
    echo -n "VPN: "
    if [[ "$ENABLE_VPN" == "true" ]]; then
        if [[ "$VPN_ACTIVE" == "true" ]]; then
            echo -e "${GREEN}✓ Connected${NC}"
        else
            echo -e "${YELLOW}○ Disconnected${NC}"
        fi
    else
        echo -e "${BLUE}○ Disabled${NC}"
    fi

    # Python check
    echo -n "Python3: "
    if command -v python3 &> /dev/null; then
        local version=$(python3 --version | cut -d' ' -f2)
        echo -e "${GREEN}✓ ${version}${NC}"
    else
        echo -e "${RED}✗ Not found${NC}"
    fi

    # Disk space check
    echo -n "Disk Space: "
    local disk_usage=$(df -h "$SCRIPT_DIR" | awk 'NR==2 {print $5}' | sed 's/%//')
    if [[ $disk_usage -lt 80 ]]; then
        echo -e "${GREEN}✓ ${disk_usage}% used${NC}"
    elif [[ $disk_usage -lt 90 ]]; then
        echo -e "${YELLOW}⚠ ${disk_usage}% used${NC}"
    else
        echo -e "${RED}✗ ${disk_usage}% used${NC}"
    fi

    # Provider check
    echo -n "Providers: "
    local provider_count=0
    for provider in "${PROVIDERS[@]}"; do
        if [[ -d "${PROVIDERS_DIR}/${provider}" ]]; then
            ((provider_count++))
        fi
    done
    echo -e "${GREEN}✓ ${provider_count}/${#PROVIDERS[@]} available${NC}"

    echo ""
}

# Show statistics
show_stats() {
    echo -e "${CYAN}EmailGen Statistics${NC}"
    echo "━━━━━━━━━━━━━━━━━━━"

    echo "Total runs: $(get_state total_runs)"
    echo -e "Successful: ${GREEN}$(get_state successful_runs)${NC}"
    echo -e "Failed: ${RED}$(get_state failed_runs)${NC}"
    echo "Last provider: $(get_state last_provider_run)"
    echo "Last run: $(get_state last_run_time)"

    echo ""
    echo -e "${CYAN}Provider Results:${NC}"

    for provider in "${PROVIDERS[@]}"; do
        if [[ -f "${PROVIDERS_DIR}/${provider}/result.json" ]]; then
            local email=""
            local captcha=""
            local verified=""

            if command -v jq &> /dev/null; then
                email=$(jq -r '.account_identifier // "N/A"' "${PROVIDERS_DIR}/${provider}/result.json")
                captcha=$(jq -r '.encountered.captcha // false' "${PROVIDERS_DIR}/${provider}/result.json")
                verified=$(jq -r '.verification_received // false' "${PROVIDERS_DIR}/${provider}/result.json")
            fi

            printf "  %-15s Email: %-30s CAPTCHA: %-5s Verified: %s\n" \
                "$provider" "$email" "$captcha" "$verified"
        fi
    done

    echo ""
}

# Interactive menu
interactive_menu() {
    while true; do
        clear
        print_banner

        echo "Main Menu"
        echo "━━━━━━━━━"
        echo "1) Run single provider"
        echo "2) Run all providers"
        echo "3) List providers"
        echo "4) Health check"
        echo "5) Show statistics"
        echo "6) VPN management"
        echo "7) Docker management"
        echo "8) Backup management"
        echo "9) Configuration"
        echo "0) Exit"
        echo ""

        read -p "Select option: " choice

        case $choice in
            1)
                echo ""
                list_providers
                read -p "Enter provider name: " provider
                run_provider "$provider"
                read -p "Press Enter to continue..."
                ;;
            2)
                run_all_providers
                read -p "Press Enter to continue..."
                ;;
            3)
                echo ""
                list_providers
                read -p "Press Enter to continue..."
                ;;
            4)
                echo ""
                health_check
                read -p "Press Enter to continue..."
                ;;
            5)
                echo ""
                show_stats
                read -p "Press Enter to continue..."
                ;;
            6)
                vpn_menu
                ;;
            7)
                docker_menu
                ;;
            8)
                backup_menu
                ;;
            9)
                config_menu
                ;;
            0)
                echo "Goodbye!"
                exit 0
                ;;
            *)
                print_error "Invalid option"
                sleep 1
                ;;
        esac
    done
}

# VPN submenu
vpn_menu() {
    while true; do
        clear
        echo -e "${CYAN}VPN Management${NC}"
        echo "━━━━━━━━━━━━━━"
        echo "1) Connect VPN"
        echo "2) Disconnect VPN"
        echo "3) VPN status"
        echo "4) Back to main menu"
        echo ""

        read -p "Select option: " choice

        case $choice in
            1)
                vpn_connect
                read -p "Press Enter to continue..."
                ;;
            2)
                vpn_disconnect
                read -p "Press Enter to continue..."
                ;;
            3)
                vpn_status
                read -p "Press Enter to continue..."
                ;;
            4)
                return
                ;;
            *)
                print_error "Invalid option"
                sleep 1
                ;;
        esac
    done
}

# Docker submenu
docker_menu() {
    while true; do
        clear
        echo -e "${CYAN}Docker Management${NC}"
        echo "━━━━━━━━━━━━━━━━━━"
        echo "1) Check Docker status"
        echo "2) Start Docker"
        echo "3) Build all images"
        echo "4) Clean Docker images"
        echo "5) Back to main menu"
        echo ""

        read -p "Select option: " choice

        case $choice in
            1)
                check_docker
                read -p "Press Enter to continue..."
                ;;
            2)
                start_docker
                read -p "Press Enter to continue..."
                ;;
            3)
                build_all_images
                read -p "Press Enter to continue..."
                ;;
            4)
                clean_docker_images
                read -p "Press Enter to continue..."
                ;;
            5)
                return
                ;;
            *)
                print_error "Invalid option"
                sleep 1
                ;;
        esac
    done
}

# Build all Docker images
build_all_images() {
    if ! check_docker; then
        print_error "Docker is not running"
        return 1
    fi

    print_info "Building all provider images..."

    for provider in "${PROVIDERS[@]}"; do
        if [[ -d "${PROVIDERS_DIR}/${provider}" ]]; then
            print_info "Building ${provider}..."
            cd "${PROVIDERS_DIR}/${provider}"
            if docker build -t "emailgen-${provider}:latest" .; then
                print_success "${provider} image built"
            else
                print_error "Failed to build ${provider}"
            fi
        fi
    done
}

# Clean Docker images
clean_docker_images() {
    if ! check_docker; then
        print_error "Docker is not running"
        return 1
    fi

    print_info "Cleaning EmailGen Docker images..."

    for provider in "${PROVIDERS[@]}"; do
        if docker images | grep -q "emailgen-${provider}"; then
            docker rmi "emailgen-${provider}:latest"
            print_success "Removed emailgen-${provider} image"
        fi
    done

    # Clean dangling images
    docker image prune -f
}

# Main execution
main() {
    # Initialize
    init_environment
    load_config

    # Parse command line arguments
    case "${1:-}" in
        run)
            shift
            if [[ -n "${1:-}" ]]; then
                run_provider "$1" "${2:-}"
            else
                run_all_providers
            fi
            ;;
        list)
            list_providers
            ;;
        health)
            health_check
            ;;
        stats)
            show_stats
            ;;
        vpn)
            shift
            case "${1:-}" in
                start|connect)
                    vpn_connect
                    ;;
                stop|disconnect)
                    vpn_disconnect
                    ;;
                status)
                    vpn_status
                    ;;
                *)
                    print_error "Usage: $0 vpn {start|stop|status}"
                    ;;
            esac
            ;;
        docker)
            shift
            case "${1:-}" in
                start)
                    start_docker
                    ;;
                status)
                    check_docker
                    ;;
                build)
                    build_all_images
                    ;;
                clean)
                    clean_docker_images
                    ;;
                *)
                    print_error "Usage: $0 docker {start|status|build|clean}"
                    ;;
            esac
            ;;
        menu|interactive)
            interactive_menu
            ;;
        help|--help|-h)
            echo "EmailGen Master Control Script"
            echo ""
            echo "Usage: $0 [command] [options]"
            echo ""
            echo "Commands:"
            echo "  run [provider]    Run specific provider or all if none specified"
            echo "  list              List all available providers"
            echo "  health            Perform system health check"
            echo "  stats             Show execution statistics"
            echo "  vpn {cmd}         VPN management (start|stop|status)"
            echo "  docker {cmd}      Docker management (start|status|build|clean)"
            echo "  menu              Interactive menu mode"
            echo "  help              Show this help message"
            echo ""
            echo "Examples:"
            echo "  $0 run protonmail      # Run ProtonMail provider"
            echo "  $0 run                 # Run all providers"
            echo "  $0 health              # Check system health"
            echo "  $0 menu                # Start interactive mode"
            ;;
        *)
            if [[ -n "${1:-}" ]]; then
                print_error "Unknown command: $1"
                echo "Use '$0 help' for usage information"
                exit 1
            else
                interactive_menu
            fi
            ;;
    esac
}

# Cleanup on exit
cleanup() {
    # Disconnect VPN if connected
    if [[ "$VPN_ACTIVE" == "true" ]]; then
        print_info "Cleaning up..."
        vpn_disconnect
    fi
}

trap cleanup EXIT

# Run main
main "$@"