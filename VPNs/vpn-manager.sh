#!/usr/bin/env bash
set -euo pipefail

# Advanced VPN Manager with State Persistence and Auto-Reconnect
# For EmailGen Project

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STATE_FILE="${SCRIPT_DIR}/.vpn_state"
CONFIG_DIR="${SCRIPT_DIR}/configs"
LOG_FILE="${SCRIPT_DIR}/vpn.log"
PID_FILE="${SCRIPT_DIR}/.vpn_monitor.pid"

# Default settings
DEFAULT_CONFIG="${SCRIPT_DIR}/dark_dog.conf.ini"
INTERFACE="wg0"
AUTO_RECONNECT=${AUTO_RECONNECT:-true}
RECONNECT_INTERVAL=${RECONNECT_INTERVAL:-30}
MAX_RECONNECT_ATTEMPTS=${MAX_RECONNECT_ATTEMPTS:-5}
HEALTH_CHECK_INTERVAL=${HEALTH_CHECK_INTERVAL:-60}
ENABLE_LOGGING=${ENABLE_LOGGING:-true}

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
MAGENTA='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m'

# State structure
declare -A STATE=(
    [connected]=false
    [config_file]=""
    [connect_time]=""
    [last_check]=""
    [reconnect_count]=0
    [total_uptime]=0
    [last_ip]=""
    [profile]="default"
)

# Logging
log() {
    local level="$1"
    shift
    local message="$*"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')

    if [[ "$ENABLE_LOGGING" == "true" ]]; then
        echo "[${timestamp}] [${level}] ${message}" >> "$LOG_FILE"
    fi

    case "$level" in
        ERROR)
            echo -e "${RED}[ERROR]${NC} ${message}" >&2
            ;;
        SUCCESS)
            echo -e "${GREEN}[SUCCESS]${NC} ${message}"
            ;;
        WARNING)
            echo -e "${YELLOW}[WARNING]${NC} ${message}"
            ;;
        INFO)
            echo -e "${BLUE}[INFO]${NC} ${message}"
            ;;
        DEBUG)
            if [[ "${DEBUG:-false}" == "true" ]]; then
                echo -e "${MAGENTA}[DEBUG]${NC} ${message}"
            fi
            ;;
    esac
}

# Initialize environment
init() {
    # Create directories
    mkdir -p "$CONFIG_DIR"

    # Initialize state file
    if [[ ! -f "$STATE_FILE" ]]; then
        save_state
    fi

    # Create sample configs if they don't exist
    if [[ ! -f "${CONFIG_DIR}/profiles.conf" ]]; then
        create_sample_profiles
    fi

    # Check for required tools
    check_requirements
}

# Check system requirements
check_requirements() {
    local missing_tools=()

    # Check for WireGuard
    if ! command -v wg &> /dev/null; then
        missing_tools+=("wireguard-tools")
    fi

    # Check for ip command
    if ! command -v ip &> /dev/null; then
        missing_tools+=("iproute2")
    fi

    # Check for curl (for IP checking)
    if ! command -v curl &> /dev/null; then
        missing_tools+=("curl")
    fi

    if [[ ${#missing_tools[@]} -gt 0 ]]; then
        log ERROR "Missing required tools: ${missing_tools[*]}"
        log INFO "Install with:"

        if [[ "$OSTYPE" == "darwin"* ]]; then
            log INFO "  brew install ${missing_tools[*]}"
        elif [[ -f /etc/debian_version ]]; then
            log INFO "  sudo apt-get install ${missing_tools[*]}"
        elif [[ -f /etc/redhat-release ]]; then
            log INFO "  sudo yum install ${missing_tools[*]}"
        fi

        exit 1
    fi
}

# Create sample profile configurations
create_sample_profiles() {
    cat > "${CONFIG_DIR}/profiles.conf" <<'EOF'
# VPN Profile Configurations
# Format: PROFILE_NAME|CONFIG_FILE|DESCRIPTION

default|dark_dog.conf.ini|Default VPN configuration
highsecurity|high_security.conf|High security profile with kill switch
streaming|streaming.conf|Optimized for streaming services
privacy|privacy.conf|Maximum privacy settings

# Profile-specific settings
# Format: PROFILE_NAME|SETTING|VALUE

default|AUTO_RECONNECT|true
default|KILL_SWITCH|false
highsecurity|KILL_SWITCH|true
highsecurity|DNS_LEAK_PROTECTION|true
streaming|PREFERRED_LOCATION|us-west
privacy|MULTI_HOP|true
EOF
}

# Load state
load_state() {
    if [[ -f "$STATE_FILE" ]]; then
        while IFS='=' read -r key value; do
            STATE[$key]="$value"
        done < "$STATE_FILE"
    fi
}

# Save state
save_state() {
    {
        for key in "${!STATE[@]}"; do
            echo "${key}=${STATE[$key]}"
        done
    } > "$STATE_FILE"
}

# Get current public IP
get_public_ip() {
    local ip=""

    # Try multiple services for redundancy
    for service in "ifconfig.me" "icanhazip.com" "ipinfo.io/ip"; do
        ip=$(curl -s --max-time 5 "https://${service}" 2>/dev/null)
        if [[ -n "$ip" ]]; then
            echo "$ip"
            return 0
        fi
    done

    echo "unknown"
    return 1
}

# Check VPN health
check_health() {
    # Check if interface exists
    if ! ip link show "$INTERFACE" &> /dev/null; then
        return 1
    fi

    # Check if interface is up
    if ! ip link show "$INTERFACE" | grep -q "UP"; then
        return 1
    fi

    # Check for active peers
    local peers=$(wg show "$INTERFACE" peers 2>/dev/null | wc -l)
    if [[ $peers -eq 0 ]]; then
        return 1
    fi

    # Check for recent handshake (within 3 minutes)
    local latest_handshake=$(wg show "$INTERFACE" latest-handshakes 2>/dev/null | awk '{print $2}' | head -1)
    if [[ -n "$latest_handshake" ]]; then
        local current_time=$(date +%s)
        local time_diff=$((current_time - latest_handshake))

        if [[ $time_diff -gt 180 ]]; then
            log WARNING "No recent handshake (${time_diff} seconds ago)"
            return 1
        fi
    fi

    return 0
}

# Connect to VPN
connect_vpn() {
    local config_file="${1:-$DEFAULT_CONFIG}"
    local profile="${2:-default}"

    # Check if already connected
    if [[ "${STATE[connected]}" == "true" ]] && check_health; then
        log WARNING "VPN is already connected"
        return 0
    fi

    # Validate configuration
    if [[ ! -f "$config_file" ]]; then
        log ERROR "Configuration file not found: $config_file"
        return 1
    fi

    # Check for placeholder values
    if grep -q "YOUR_PRIVATE_KEY_HERE\|SERVER_PUBLIC_KEY_HERE" "$config_file"; then
        log ERROR "Configuration contains placeholder values"
        log INFO "Please update the configuration with actual keys"
        return 1
    fi

    log INFO "Connecting to VPN using profile: $profile"

    # Store original IP
    local original_ip=$(get_public_ip)
    STATE[last_ip]="$original_ip"

    # Bring up the interface
    if wg-quick up "$config_file" 2>&1 | tee -a "$LOG_FILE"; then
        STATE[connected]=true
        STATE[config_file]="$config_file"
        STATE[connect_time]=$(date '+%s')
        STATE[profile]="$profile"
        STATE[reconnect_count]=0
        save_state

        # Wait for connection to stabilize
        sleep 2

        # Verify connection
        local new_ip=$(get_public_ip)
        if [[ "$new_ip" != "$original_ip" ]] && [[ "$new_ip" != "unknown" ]]; then
            log SUCCESS "VPN connected successfully"
            log INFO "Original IP: $original_ip"
            log INFO "VPN IP: $new_ip"

            # Start monitor if auto-reconnect is enabled
            if [[ "$AUTO_RECONNECT" == "true" ]]; then
                start_monitor
            fi

            return 0
        else
            log WARNING "VPN connected but IP unchanged"
            return 0
        fi
    else
        log ERROR "Failed to connect VPN"
        STATE[connected]=false
        save_state
        return 1
    fi
}

# Disconnect VPN
disconnect_vpn() {
    load_state

    if [[ "${STATE[connected]}" != "true" ]]; then
        log INFO "VPN is not connected"
        return 0
    fi

    log INFO "Disconnecting VPN..."

    # Stop monitor
    stop_monitor

    # Calculate uptime
    if [[ -n "${STATE[connect_time]}" ]]; then
        local current_time=$(date '+%s')
        local session_time=$((current_time - STATE[connect_time]))
        local total_uptime=$((STATE[total_uptime] + session_time))
        STATE[total_uptime]=$total_uptime

        log INFO "Session duration: $(format_duration $session_time)"
    fi

    # Bring down the interface
    if [[ -n "${STATE[config_file]}" ]]; then
        wg-quick down "${STATE[config_file]}" 2>&1 | tee -a "$LOG_FILE"
    fi

    # Verify disconnection
    if ! ip link show "$INTERFACE" &> /dev/null; then
        log SUCCESS "VPN disconnected successfully"

        # Show restored IP
        local current_ip=$(get_public_ip)
        log INFO "Restored IP: $current_ip"
    else
        log WARNING "VPN interface may still be active"
    fi

    # Update state
    STATE[connected]=false
    STATE[connect_time]=""
    save_state

    return 0
}

# Reconnect VPN
reconnect_vpn() {
    local max_attempts="${1:-$MAX_RECONNECT_ATTEMPTS}"

    log INFO "Attempting to reconnect VPN..."

    load_state
    local config_file="${STATE[config_file]}"
    local profile="${STATE[profile]}"

    disconnect_vpn

    local attempt=1
    while [[ $attempt -le $max_attempts ]]; do
        log INFO "Reconnection attempt $attempt/$max_attempts"

        if connect_vpn "$config_file" "$profile"; then
            STATE[reconnect_count]=$((STATE[reconnect_count] + 1))
            save_state
            return 0
        fi

        if [[ $attempt -lt $max_attempts ]]; then
            log INFO "Waiting ${RECONNECT_INTERVAL} seconds before retry..."
            sleep "$RECONNECT_INTERVAL"
        fi

        ((attempt++))
    done

    log ERROR "Failed to reconnect after $max_attempts attempts"
    return 1
}

# Start connection monitor
start_monitor() {
    # Check if monitor is already running
    if [[ -f "$PID_FILE" ]]; then
        local pid=$(cat "$PID_FILE")
        if kill -0 "$pid" 2>/dev/null; then
            log INFO "Monitor already running (PID: $pid)"
            return 0
        fi
    fi

    log INFO "Starting connection monitor..."

    {
        while true; do
            sleep "$HEALTH_CHECK_INTERVAL"

            if ! check_health; then
                log WARNING "VPN health check failed"

                if [[ "$AUTO_RECONNECT" == "true" ]]; then
                    reconnect_vpn
                else
                    log ERROR "VPN disconnected (auto-reconnect disabled)"
                    break
                fi
            fi

            # Update last check time
            STATE[last_check]=$(date '+%s')
            save_state
        done
    } &

    local monitor_pid=$!
    echo "$monitor_pid" > "$PID_FILE"
    log INFO "Monitor started (PID: $monitor_pid)"
}

# Stop connection monitor
stop_monitor() {
    if [[ -f "$PID_FILE" ]]; then
        local pid=$(cat "$PID_FILE")

        if kill -0 "$pid" 2>/dev/null; then
            kill "$pid"
            log INFO "Monitor stopped (PID: $pid)"
        fi

        rm -f "$PID_FILE"
    fi
}

# Show VPN status
show_status() {
    load_state

    echo -e "${CYAN}═══════════════════════════════════════════${NC}"
    echo -e "${CYAN}           VPN Connection Status            ${NC}"
    echo -e "${CYAN}═══════════════════════════════════════════${NC}"

    # Connection status
    if [[ "${STATE[connected]}" == "true" ]] && check_health; then
        echo -e "Status: ${GREEN}● Connected${NC}"

        # Show connection details
        echo -e "Profile: ${STATE[profile]}"
        echo -e "Config: $(basename "${STATE[config_file]}")"

        # Calculate and show uptime
        if [[ -n "${STATE[connect_time]}" ]]; then
            local current_time=$(date '+%s')
            local uptime=$((current_time - STATE[connect_time]))
            echo -e "Uptime: $(format_duration $uptime)"
        fi

        # Show current IP
        echo -e "Current IP: $(get_public_ip)"

        # Show interface details
        echo ""
        echo "Interface Details:"
        wg show "$INTERFACE" 2>/dev/null | sed 's/^/  /'

        # Show data transfer
        local rx_bytes=$(wg show "$INTERFACE" transfer 2>/dev/null | awk '{sum+=$2} END {print sum}')
        local tx_bytes=$(wg show "$INTERFACE" transfer 2>/dev/null | awk '{sum+=$3} END {print sum}')

        if [[ -n "$rx_bytes" ]] && [[ -n "$tx_bytes" ]]; then
            echo ""
            echo "Data Transfer:"
            echo "  Downloaded: $(format_bytes $rx_bytes)"
            echo "  Uploaded: $(format_bytes $tx_bytes)"
        fi
    else
        echo -e "Status: ${RED}● Disconnected${NC}"

        if [[ -n "${STATE[last_ip]}" ]]; then
            echo -e "Last Known IP: ${STATE[last_ip]}"
        fi
    fi

    # Show statistics
    echo ""
    echo "Statistics:"
    echo "  Total Uptime: $(format_duration ${STATE[total_uptime]:-0})"
    echo "  Reconnections: ${STATE[reconnect_count]:-0}"

    if [[ -n "${STATE[last_check]}" ]]; then
        local current_time=$(date '+%s')
        local time_since=$((current_time - STATE[last_check]))
        echo "  Last Health Check: $(format_duration $time_since) ago"
    fi

    # Show monitor status
    if [[ -f "$PID_FILE" ]]; then
        local pid=$(cat "$PID_FILE")
        if kill -0 "$pid" 2>/dev/null; then
            echo -e "  Monitor: ${GREEN}Running${NC} (PID: $pid)"
        else
            echo -e "  Monitor: ${RED}Stopped${NC}"
        fi
    else
        echo -e "  Monitor: ${YELLOW}Not running${NC}"
    fi

    echo -e "${CYAN}═══════════════════════════════════════════${NC}"
}

# Format duration helper
format_duration() {
    local seconds=$1
    local days=$((seconds / 86400))
    local hours=$(((seconds % 86400) / 3600))
    local minutes=$(((seconds % 3600) / 60))
    local secs=$((seconds % 60))

    local result=""
    [[ $days -gt 0 ]] && result="${days}d "
    [[ $hours -gt 0 ]] && result="${result}${hours}h "
    [[ $minutes -gt 0 ]] && result="${result}${minutes}m "
    result="${result}${secs}s"

    echo "$result"
}

# Format bytes helper
format_bytes() {
    local bytes=$1

    if [[ $bytes -lt 1024 ]]; then
        echo "${bytes} B"
    elif [[ $bytes -lt 1048576 ]]; then
        echo "$(echo "scale=2; $bytes / 1024" | bc) KB"
    elif [[ $bytes -lt 1073741824 ]]; then
        echo "$(echo "scale=2; $bytes / 1048576" | bc) MB"
    else
        echo "$(echo "scale=2; $bytes / 1073741824" | bc) GB"
    fi
}

# List available profiles
list_profiles() {
    echo -e "${CYAN}Available VPN Profiles:${NC}"
    echo "━━━━━━━━━━━━━━━━━━━━━━━"

    if [[ -f "${CONFIG_DIR}/profiles.conf" ]]; then
        while IFS='|' read -r name config desc; do
            [[ "$name" =~ ^#.*$ ]] && continue
            [[ -z "$name" ]] && continue

            local status="○"
            load_state
            if [[ "${STATE[profile]}" == "$name" ]] && [[ "${STATE[connected]}" == "true" ]]; then
                status="●"
            fi

            printf "  %s %-15s - %s\n" "$status" "$name" "$desc"
        done < "${CONFIG_DIR}/profiles.conf"
    else
        log WARNING "No profiles configured"
    fi
}

# Import new configuration
import_config() {
    local source_file="$1"
    local profile_name="${2:-imported}"

    if [[ ! -f "$source_file" ]]; then
        log ERROR "Source file not found: $source_file"
        return 1
    fi

    local dest_file="${CONFIG_DIR}/${profile_name}.conf"

    cp "$source_file" "$dest_file"
    log SUCCESS "Configuration imported as profile: $profile_name"

    # Add to profiles list
    echo "${profile_name}|${profile_name}.conf|Imported configuration" >> "${CONFIG_DIR}/profiles.conf"
}

# Main command handler
main() {
    # Initialize
    init

    case "${1:-}" in
        connect|start)
            shift
            connect_vpn "$@"
            ;;
        disconnect|stop)
            disconnect_vpn
            ;;
        reconnect|restart)
            reconnect_vpn
            ;;
        status)
            show_status
            ;;
        monitor)
            case "${2:-}" in
                start)
                    start_monitor
                    ;;
                stop)
                    stop_monitor
                    ;;
                *)
                    log ERROR "Usage: $0 monitor {start|stop}"
                    ;;
            esac
            ;;
        profiles|list)
            list_profiles
            ;;
        import)
            shift
            import_config "$@"
            ;;
        health)
            if check_health; then
                log SUCCESS "VPN health check passed"
            else
                log ERROR "VPN health check failed"
                exit 1
            fi
            ;;
        logs)
            if [[ -f "$LOG_FILE" ]]; then
                tail -f "$LOG_FILE"
            else
                log WARNING "No log file found"
            fi
            ;;
        clear-logs)
            > "$LOG_FILE"
            log SUCCESS "Logs cleared"
            ;;
        reset)
            disconnect_vpn
            rm -f "$STATE_FILE" "$PID_FILE"
            log SUCCESS "VPN state reset"
            ;;
        help|--help|-h)
            cat <<EOF
Advanced VPN Manager

Usage: $0 [command] [options]

Commands:
  connect [config] [profile]  Connect to VPN
  disconnect                   Disconnect from VPN
  reconnect                    Reconnect VPN
  status                       Show detailed status
  monitor start|stop           Manage connection monitor
  profiles                     List available profiles
  import <file> [name]         Import new configuration
  health                       Check VPN health
  logs                         Show live logs
  clear-logs                   Clear log file
  reset                        Reset all state
  help                         Show this help

Environment Variables:
  AUTO_RECONNECT              Enable auto-reconnect (default: true)
  RECONNECT_INTERVAL          Seconds between reconnect attempts (default: 30)
  MAX_RECONNECT_ATTEMPTS      Maximum reconnection attempts (default: 5)
  HEALTH_CHECK_INTERVAL       Seconds between health checks (default: 60)
  ENABLE_LOGGING              Enable logging to file (default: true)
  DEBUG                       Enable debug output (default: false)

Examples:
  $0 connect                  # Connect with default config
  $0 connect custom.conf vpn1 # Connect with custom config and profile
  $0 status                   # Show detailed connection status
  $0 monitor start            # Start connection monitoring

EOF
            ;;
        *)
            if [[ -n "${1:-}" ]]; then
                log ERROR "Unknown command: $1"
            fi
            show_status
            ;;
    esac
}

# Run main
main "$@"