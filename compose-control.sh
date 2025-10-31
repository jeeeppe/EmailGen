#!/usr/bin/env bash
set -euo pipefail

# Docker Compose Control Script for EmailGen
# Manages orchestrated execution of all providers

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export COMPOSE_PROJECT_NAME="emailgen"
export RUN_ID="${RUN_ID:-$(date +%Y%m%d_%H%M%S)}"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

# Functions
print_banner() {
    echo -e "${CYAN}"
    echo "╔════════════════════════════════════════════╗"
    echo "║     EmailGen Docker Compose Controller     ║"
    echo "╚════════════════════════════════════════════╝"
    echo -e "${NC}"
}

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

# Check Docker and Docker Compose
check_requirements() {
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed"
        exit 1
    fi

    if ! docker info &> /dev/null; then
        log_error "Docker daemon is not running"
        exit 1
    fi

    if ! command -v docker-compose &> /dev/null; then
        # Try docker compose (v2)
        if ! docker compose version &> /dev/null; then
            log_error "Docker Compose is not installed"
            exit 1
        fi
        # Use docker compose v2
        COMPOSE_CMD="docker compose"
    else
        COMPOSE_CMD="docker-compose"
    fi

    log_success "Docker and Docker Compose are available"
}

# Prepare environment files
prepare_env_files() {
    log_info "Preparing environment files..."

    local providers=("protonmail" "atomicmail" "tmail" "guerrillamail" "mailinator")

    for provider in "${providers[@]}"; do
        local env_file="${SCRIPT_DIR}/providers/${provider}/.env"
        local env_example="${SCRIPT_DIR}/providers/${provider}/.env.example"

        if [[ ! -f "$env_file" ]] && [[ -f "$env_example" ]]; then
            log_info "Creating .env for ${provider}"
            cp "$env_example" "$env_file"
        fi
    done

    # Create global .env if not exists
    if [[ ! -f "${SCRIPT_DIR}/.env" ]]; then
        cat > "${SCRIPT_DIR}/.env" <<EOF
# EmailGen Docker Compose Environment
RUN_ID=${RUN_ID}
HEADLESS=true
VERIFICATION_TIMEOUT=600
WORKER_CONCURRENCY=2
GRAFANA_USER=admin
GRAFANA_PASSWORD=emailgen
EOF
        log_success "Created global .env file"
    fi
}

# Build all images
build_images() {
    log_info "Building all Docker images..."

    if $COMPOSE_CMD build --parallel; then
        log_success "All images built successfully"
    else
        log_error "Failed to build some images"
        return 1
    fi
}

# Run single provider
run_provider() {
    local provider="$1"

    log_info "Running provider: ${provider}"

    if $COMPOSE_CMD run --rm "$provider"; then
        log_success "Provider ${provider} completed"
    else
        log_error "Provider ${provider} failed"
        return 1
    fi
}

# Run all providers sequentially
run_all_sequential() {
    log_info "Running all providers sequentially..."

    local providers=("protonmail" "atomicmail" "tmail" "guerrillamail" "mailinator")
    local failed=()

    for provider in "${providers[@]}"; do
        echo ""
        echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
        echo -e "${CYAN}Running: ${provider}${NC}"
        echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

        if ! run_provider "$provider"; then
            failed+=("$provider")
        fi

        # Optional delay between providers
        if [[ -n "${PROVIDER_DELAY:-}" ]]; then
            log_info "Waiting ${PROVIDER_DELAY} seconds..."
            sleep "$PROVIDER_DELAY"
        fi
    done

    # Run aggregator
    log_info "Running results aggregator..."
    $COMPOSE_CMD run --rm aggregator

    # Summary
    echo ""
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    if [[ ${#failed[@]} -eq 0 ]]; then
        log_success "All providers completed successfully!"
    else
        log_warning "Failed providers: ${failed[*]}"
    fi
}

# Run all providers in parallel
run_all_parallel() {
    log_info "Running all providers in parallel..."

    # Start all provider services
    if $COMPOSE_CMD up -d protonmail atomicmail tmail guerrillamail mailinator; then
        log_success "All providers started"

        # Wait for completion
        log_info "Waiting for providers to complete..."
        $COMPOSE_CMD wait protonmail atomicmail tmail guerrillamail mailinator

        # Run aggregator
        log_info "Running results aggregator..."
        $COMPOSE_CMD run --rm aggregator

        log_success "Parallel execution completed"
    else
        log_error "Failed to start providers"
        return 1
    fi
}

# Show status
show_status() {
    echo -e "${CYAN}Container Status:${NC}"
    $COMPOSE_CMD ps

    echo ""
    echo -e "${CYAN}Recent Logs:${NC}"
    $COMPOSE_CMD logs --tail=5
}

# Clean up
cleanup() {
    log_info "Cleaning up containers and networks..."

    $COMPOSE_CMD down --volumes --remove-orphans

    log_success "Cleanup completed"
}

# Start monitoring stack
start_monitoring() {
    log_info "Starting monitoring stack..."

    $COMPOSE_CMD --profile monitoring up -d

    log_success "Monitoring stack started"
    log_info "Grafana available at: http://localhost:3000"
    log_info "Credentials: admin / emailgen"
}

# Stop monitoring stack
stop_monitoring() {
    log_info "Stopping monitoring stack..."

    $COMPOSE_CMD --profile monitoring down

    log_success "Monitoring stack stopped"
}

# Start queue system
start_queue() {
    log_info "Starting queue system..."

    $COMPOSE_CMD --profile queue up -d

    log_success "Queue system started"
    log_info "Redis available at: localhost:6379"
}

# Stop queue system
stop_queue() {
    log_info "Stopping queue system..."

    $COMPOSE_CMD --profile queue down

    log_success "Queue system stopped"
}

# Show logs
show_logs() {
    local service="${1:-}"

    if [[ -n "$service" ]]; then
        $COMPOSE_CMD logs -f "$service"
    else
        $COMPOSE_CMD logs -f
    fi
}

# Main menu
show_menu() {
    while true; do
        clear
        print_banner

        echo "Select an option:"
        echo "━━━━━━━━━━━━━━━━"
        echo "1) Build all images"
        echo "2) Run all providers (sequential)"
        echo "3) Run all providers (parallel)"
        echo "4) Run single provider"
        echo "5) Show status"
        echo "6) Show logs"
        echo "7) Start monitoring"
        echo "8) Stop monitoring"
        echo "9) Clean up"
        echo "0) Exit"
        echo ""

        read -p "Choice: " choice

        case $choice in
            1)
                build_images
                read -p "Press Enter to continue..."
                ;;
            2)
                run_all_sequential
                read -p "Press Enter to continue..."
                ;;
            3)
                run_all_parallel
                read -p "Press Enter to continue..."
                ;;
            4)
                echo ""
                echo "Available providers:"
                echo "  protonmail, atomicmail, tmail, guerrillamail, mailinator"
                read -p "Enter provider name: " provider
                run_provider "$provider"
                read -p "Press Enter to continue..."
                ;;
            5)
                show_status
                read -p "Press Enter to continue..."
                ;;
            6)
                echo ""
                echo "Enter service name (or leave empty for all):"
                read -p "Service: " service
                show_logs "$service"
                ;;
            7)
                start_monitoring
                read -p "Press Enter to continue..."
                ;;
            8)
                stop_monitoring
                read -p "Press Enter to continue..."
                ;;
            9)
                cleanup
                read -p "Press Enter to continue..."
                ;;
            0)
                echo "Goodbye!"
                exit 0
                ;;
            *)
                log_error "Invalid option"
                sleep 1
                ;;
        esac
    done
}

# Main execution
main() {
    cd "$SCRIPT_DIR"

    case "${1:-}" in
        build)
            check_requirements
            prepare_env_files
            build_images
            ;;
        run)
            check_requirements
            prepare_env_files
            shift
            if [[ -n "${1:-}" ]]; then
                run_provider "$1"
            else
                run_all_sequential
            fi
            ;;
        parallel)
            check_requirements
            prepare_env_files
            run_all_parallel
            ;;
        status|ps)
            check_requirements
            show_status
            ;;
        logs)
            check_requirements
            shift
            show_logs "${1:-}"
            ;;
        monitor|monitoring)
            check_requirements
            case "${2:-start}" in
                start)
                    start_monitoring
                    ;;
                stop)
                    stop_monitoring
                    ;;
                *)
                    log_error "Usage: $0 monitor {start|stop}"
                    ;;
            esac
            ;;
        queue)
            check_requirements
            case "${2:-start}" in
                start)
                    start_queue
                    ;;
                stop)
                    stop_queue
                    ;;
                *)
                    log_error "Usage: $0 queue {start|stop}"
                    ;;
            esac
            ;;
        clean|cleanup|down)
            check_requirements
            cleanup
            ;;
        menu)
            check_requirements
            prepare_env_files
            show_menu
            ;;
        help|--help|-h)
            echo "EmailGen Docker Compose Controller"
            echo ""
            echo "Usage: $0 [command] [options]"
            echo ""
            echo "Commands:"
            echo "  build              Build all Docker images"
            echo "  run [provider]     Run provider(s) sequentially"
            echo "  parallel           Run all providers in parallel"
            echo "  status             Show container status"
            echo "  logs [service]     Show logs (follow mode)"
            echo "  monitor {cmd}      Manage monitoring (start|stop)"
            echo "  queue {cmd}        Manage queue system (start|stop)"
            echo "  clean              Clean up containers and volumes"
            echo "  menu               Interactive menu"
            echo "  help               Show this help"
            echo ""
            echo "Examples:"
            echo "  $0 build                  # Build all images"
            echo "  $0 run                    # Run all providers"
            echo "  $0 run protonmail         # Run single provider"
            echo "  $0 parallel               # Run all in parallel"
            echo "  $0 logs protonmail        # Show ProtonMail logs"
            echo ""
            echo "Environment Variables:"
            echo "  RUN_ID               Unique run identifier"
            echo "  PROVIDER_DELAY       Delay between providers (seconds)"
            echo "  HEADLESS            Run browsers in headless mode"
            ;;
        *)
            if [[ -n "${1:-}" ]]; then
                log_error "Unknown command: $1"
                echo "Use '$0 help' for usage"
                exit 1
            else
                check_requirements
                prepare_env_files
                show_menu
            fi
            ;;
    esac
}

# Run main
main "$@"