#!/usr/bin/env bash
set -euo pipefail

# VPN runner script for EmailGen
# This script sets up and manages VPN connections for provider testing

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
VPN_CONFIG="${VPN_CONFIG:-dark_dog.conf.ini}"
VPN_INTERFACE="${VPN_INTERFACE:-wg0}"

# Functions
print_error() {
    echo -e "${RED}Error: $1${NC}" >&2
}

print_success() {
    echo -e "${GREEN} $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}  $1${NC}"
}

check_requirements() {
    # Check if running as root
    if [[ $EUID -ne 0 ]]; then
        print_error "This script must be run as root (use sudo)"
        exit 1
    fi

    # Check for wireguard
    if ! command -v wg &> /dev/null; then
        print_error "WireGuard is not installed. Please install it first:"
        echo "  macOS: brew install wireguard-tools"
        echo "  Linux: apt-get install wireguard-tools"
        exit 1
    fi

    # Check if config file exists
    if [[ ! -f "$VPN_CONFIG" ]]; then
        print_error "VPN configuration file not found: $VPN_CONFIG"
        print_warning "Please create a valid WireGuard configuration file"
        echo ""
        echo "Example configuration format:"
        echo "  [Interface]"
        echo "  PrivateKey = YOUR_PRIVATE_KEY"
        echo "  Address = 10.0.0.2/24"
        echo "  DNS = 10.0.0.1"
        echo ""
        echo "  [Peer]"
        echo "  PublicKey = SERVER_PUBLIC_KEY"
        echo "  Endpoint = vpn.server.com:51820"
        echo "  AllowedIPs = 0.0.0.0/0"
        exit 1
    fi

    # Check if configuration has placeholder values
    if grep -q "YOUR_PRIVATE_KEY_HERE\|SERVER_PUBLIC_KEY_HERE" "$VPN_CONFIG"; then
        print_error "VPN configuration contains placeholder values"
        print_warning "Please replace placeholders with actual keys in: $VPN_CONFIG"
        exit 1
    fi
}

start_vpn() {
    print_success "Starting VPN connection..."

    # Bring up the WireGuard interface
    wg-quick up "$VPN_CONFIG"

    # Verify connection
    if ip link show "$VPN_INTERFACE" &> /dev/null; then
        print_success "VPN interface $VPN_INTERFACE is up"

        # Show connection details
        echo ""
        echo "Connection details:"
        wg show "$VPN_INTERFACE"
    else
        print_error "Failed to bring up VPN interface"
        exit 1
    fi
}

stop_vpn() {
    print_success "Stopping VPN connection..."

    if ip link show "$VPN_INTERFACE" &> /dev/null; then
        wg-quick down "$VPN_CONFIG"
        print_success "VPN disconnected"
    else
        print_warning "VPN interface $VPN_INTERFACE not found"
    fi
}

status_vpn() {
    if ip link show "$VPN_INTERFACE" &> /dev/null; then
        echo "VPN Status: Connected"
        echo ""
        wg show "$VPN_INTERFACE"
    else
        echo "VPN Status: Disconnected"
    fi
}

# Main script
case "${1:-}" in
    start)
        check_requirements
        start_vpn
        ;;
    stop)
        stop_vpn
        ;;
    restart)
        stop_vpn
        sleep 2
        check_requirements
        start_vpn
        ;;
    status)
        status_vpn
        ;;
    *)
        echo "EmailGen VPN Manager"
        echo ""
        echo "Usage: $0 {start|stop|restart|status}"
        echo ""
        echo "Commands:"
        echo "  start    - Start VPN connection"
        echo "  stop     - Stop VPN connection"
        echo "  restart  - Restart VPN connection"
        echo "  status   - Show VPN connection status"
        echo ""
        echo "Environment variables:"
        echo "  VPN_CONFIG     - Path to WireGuard config (default: dark_dog.conf.ini)"
        echo "  VPN_INTERFACE  - Interface name (default: wg0)"
        exit 1
        ;;
esac