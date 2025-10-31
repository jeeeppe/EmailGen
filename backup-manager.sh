#!/usr/bin/env bash
set -euo pipefail

# EmailGen Backup & Restore Manager
# Comprehensive backup system for artifacts, results, and configurations

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKUP_DIR="${BACKUP_DIR:-${SCRIPT_DIR}/backups}"
ARCHIVE_DIR="${ARCHIVE_DIR:-${SCRIPT_DIR}/archives}"
PROVIDERS_DIR="${SCRIPT_DIR}/providers"
LOGS_DIR="${SCRIPT_DIR}/logs"
REPORTS_DIR="${SCRIPT_DIR}/reports"

# Backup settings
BACKUP_RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-30}"
COMPRESSION_LEVEL="${COMPRESSION_LEVEL:-6}"
ENCRYPTION_ENABLED="${ENCRYPTION_ENABLED:-false}"
BACKUP_PREFIX="${BACKUP_PREFIX:-emailgen_backup}"
MAX_BACKUP_SIZE="${MAX_BACKUP_SIZE:-1G}"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
MAGENTA='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m'

# Logging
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

# Initialize backup system
init_backup_system() {
    mkdir -p "$BACKUP_DIR" "$ARCHIVE_DIR"

    # Create backup metadata file if not exists
    if [[ ! -f "${BACKUP_DIR}/.backup_metadata.json" ]]; then
        cat > "${BACKUP_DIR}/.backup_metadata.json" <<EOF
{
  "created": "$(date -Iseconds)",
  "version": "1.0",
  "backups": []
}
EOF
    fi
}

# Calculate directory size
get_dir_size() {
    local dir="$1"
    du -sh "$dir" 2>/dev/null | cut -f1
}

# Format bytes
format_bytes() {
    local bytes="$1"
    local units=("B" "KB" "MB" "GB" "TB")
    local unit=0

    while [[ $bytes -gt 1024 ]] && [[ $unit -lt 4 ]]; do
        bytes=$((bytes / 1024))
        ((unit++))
    done

    echo "${bytes}${units[$unit]}"
}

# Create backup
create_backup() {
    local backup_type="${1:-full}"
    local custom_name="${2:-}"

    log_info "Creating ${backup_type} backup..."

    # Generate backup name
    
    local timestamp=$(date +%Y%m%d_%H%M%S)
    local backup_name="${BACKUP_PREFIX}_${backup_type}_${timestamp}"

    if [[ -n "$custom_name" ]]; then
        backup_name="${custom_name}_${timestamp}"
    fi

    local backup_path="${BACKUP_DIR}/${backup_name}"

    # Create backup directory
    mkdir -p "$backup_path"

    # Backup metadata
    local metadata_file="${backup_path}/.metadata.json"
    cat > "$metadata_file" <<EOF
{
  "name": "${backup_name}",
  "type": "${backup_type}",
  "timestamp": "$(date -Iseconds)",
  "hostname": "$(hostname)",
  "user": "$(whoami)",
  "components": []
}
EOF

    # Determine what to backup based on type
    case "$backup_type" in
        full)
            backup_providers "$backup_path"
            backup_logs "$backup_path"
            backup_reports "$backup_path"
            backup_configs "$backup_path"
            ;;
        providers)
            backup_providers "$backup_path"
            ;;
        artifacts)
            backup_artifacts_only "$backup_path"
            ;;
        results)
            backup_results_only "$backup_path"
            ;;
        configs)
            backup_configs "$backup_path"
            ;;
        incremental)
            backup_incremental "$backup_path"
            ;;
        *)
            log_error "Unknown backup type: $backup_type"
            return 1
            ;;
    esac

    # Calculate backup size
    local backup_size=$(du -sb "$backup_path" | cut -f1)

    # Update metadata with size
    if command -v jq &> /dev/null; then
        jq ".size = $backup_size" "$metadata_file" > "${metadata_file}.tmp"
        mv "${metadata_file}.tmp" "$metadata_file"
    fi

    # Compress backup
    log_info "Compressing backup..."
    local archive_file="${ARCHIVE_DIR}/${backup_name}.tar.gz"

    if tar -czf "$archive_file" -C "$BACKUP_DIR" "$backup_name" 2>/dev/null; then
        log_success "Backup created: $archive_file"

        # Calculate compressed size
        local compressed_size=$(stat -f%z "$archive_file" 2>/dev/null || stat -c%s "$archive_file" 2>/dev/null)
        local compression_ratio=$((100 - (compressed_size * 100 / backup_size)))

        log_info "Original size: $(format_bytes $backup_size)"
        log_info "Compressed size: $(format_bytes $compressed_size)"
        log_info "Compression ratio: ${compression_ratio}%"

        # Encrypt if enabled
        if [[ "$ENCRYPTION_ENABLED" == "true" ]]; then
            encrypt_backup "$archive_file"
        fi

        # Clean up uncompressed backup
        rm -rf "$backup_path"

        # Update backup registry
        update_backup_registry "$backup_name" "$archive_file"

        return 0
    else
        log_error "Failed to compress backup"
        rm -rf "$backup_path"
        return 1
    fi
}

# Backup providers
backup_providers() {
    local backup_path="$1"
    local providers_backup="${backup_path}/providers"

    log_info "Backing up providers..."
    mkdir -p "$providers_backup"

    for provider_dir in "${PROVIDERS_DIR}"/*; do
        if [[ -d "$provider_dir" ]]; then
            local provider=$(basename "$provider_dir")
            log_info "  Backing up ${provider}..."

            # Create provider backup directory
            mkdir -p "${providers_backup}/${provider}"

            # Backup artifacts
            if [[ -d "${provider_dir}/artifacts" ]]; then
                cp -r "${provider_dir}/artifacts" "${providers_backup}/${provider}/"
            fi

            # Backup result.json
            if [[ -f "${provider_dir}/result.json" ]]; then
                cp "${provider_dir}/result.json" "${providers_backup}/${provider}/"
            fi

            # Backup logs if present
            if [[ -d "${provider_dir}/logs" ]]; then
                cp -r "${provider_dir}/logs" "${providers_backup}/${provider}/"
            fi

            # Backup .env (exclude sensitive data if needed)
            if [[ -f "${provider_dir}/.env" ]]; then
                # Optionally sanitize sensitive data
                if [[ "${SANITIZE_ENV:-false}" == "true" ]]; then
                    sed 's/\(PASSWORD\|KEY\|SECRET\)=.*/\1=REDACTED/' "${provider_dir}/.env" > "${providers_backup}/${provider}/.env"
                else
                    cp "${provider_dir}/.env" "${providers_backup}/${provider}/"
                fi
            fi
        fi
    done
}

# Backup artifacts only
backup_artifacts_only() {
    local backup_path="$1"

    log_info "Backing up artifacts only..."

    for provider_dir in "${PROVIDERS_DIR}"/*; do
        if [[ -d "${provider_dir}/artifacts" ]]; then
            local provider=$(basename "$provider_dir")
            mkdir -p "${backup_path}/artifacts/${provider}"
            cp -r "${provider_dir}/artifacts/"* "${backup_path}/artifacts/${provider}/" 2>/dev/null || true
        fi
    done
}

# Backup results only
backup_results_only() {
    local backup_path="$1"

    log_info "Backing up results only..."

    for provider_dir in "${PROVIDERS_DIR}"/*; do
        if [[ -f "${provider_dir}/result.json" ]]; then
            local provider=$(basename "$provider_dir")
            mkdir -p "${backup_path}/results"
            cp "${provider_dir}/result.json" "${backup_path}/results/${provider}_result.json"
        fi
    done
}

# Backup logs
backup_logs() {
    local backup_path="$1"

    if [[ -d "$LOGS_DIR" ]]; then
        log_info "Backing up logs..."
        cp -r "$LOGS_DIR" "${backup_path}/logs"
    fi
}

# Backup reports
backup_reports() {
    local backup_path="$1"

    if [[ -d "$REPORTS_DIR" ]]; then
        log_info "Backing up reports..."
        cp -r "$REPORTS_DIR" "${backup_path}/reports"
    fi
}

# Backup configurations
backup_configs() {
    local backup_path="$1"
    local configs_backup="${backup_path}/configs"

    log_info "Backing up configurations..."
    mkdir -p "$configs_backup"

    # Backup main configuration files
    local config_files=(
        ".emailgen_config"
        ".emailgen_state"
        ".env"
        "docker-compose.yml"
        "emailgen.code-workspace"
    )

    for config_file in "${config_files[@]}"; do
        if [[ -f "${SCRIPT_DIR}/${config_file}" ]]; then
            cp "${SCRIPT_DIR}/${config_file}" "$configs_backup/"
        fi
    done

    # Backup VPN configurations
    if [[ -d "${SCRIPT_DIR}/VPNs" ]]; then
        mkdir -p "${configs_backup}/VPNs"
        # Exclude actual VPN keys if sensitive
        find "${SCRIPT_DIR}/VPNs" -name "*.conf*" -exec cp {} "${configs_backup}/VPNs/" \;
    fi
}

# Incremental backup
backup_incremental() {
    local backup_path="$1"

    log_info "Creating incremental backup..."

    # Find files modified in last 24 hours
    local incremental_path="${backup_path}/incremental"
    mkdir -p "$incremental_path"

    find "$PROVIDERS_DIR" -type f -mtime -1 -exec cp --parents {} "$incremental_path" \; 2>/dev/null

    log_info "Incremental backup completed"
}

# Encrypt backup
encrypt_backup() {
    local archive_file="$1"

    log_info "Encrypting backup..."

    if command -v gpg &> /dev/null; then
        if gpg --symmetric --cipher-algo AES256 "$archive_file"; then
            rm "$archive_file"
            log_success "Backup encrypted: ${archive_file}.gpg"
        else
            log_error "Encryption failed"
        fi
    else
        log_warning "GPG not installed, skipping encryption"
    fi
}

# Restore backup
restore_backup() {
    local backup_identifier="$1"
    local restore_path="${2:-${SCRIPT_DIR}}"

    log_info "Restoring backup: $backup_identifier"

    # Find backup file
    local backup_file=""

    if [[ -f "$backup_identifier" ]]; then
        backup_file="$backup_identifier"
    else
        # Search in archives
        backup_file=$(find "$ARCHIVE_DIR" -name "*${backup_identifier}*" -type f | head -1)
    fi

    if [[ -z "$backup_file" ]]; then
        log_error "Backup not found: $backup_identifier"
        return 1
    fi

    # Handle encrypted backups
    if [[ "$backup_file" == *.gpg ]]; then
        log_info "Decrypting backup..."
        local decrypted_file="${backup_file%.gpg}"

        if gpg --decrypt "$backup_file" > "$decrypted_file"; then
            backup_file="$decrypted_file"
        else
            log_error "Failed to decrypt backup"
            return 1
        fi
    fi

    # Create restore directory
    local restore_dir="${restore_path}/restore_$(date +%Y%m%d_%H%M%S)"
    mkdir -p "$restore_dir"

    # Extract backup
    log_info "Extracting backup to: $restore_dir"

    if tar -xzf "$backup_file" -C "$restore_dir"; then
        log_success "Backup extracted successfully"

        # Show restore summary
        echo ""
        echo -e "${CYAN}Restore Summary:${NC}"
        echo "━━━━━━━━━━━━━━━━"
        echo "Location: $restore_dir"
        echo "Contents:"
        find "$restore_dir" -maxdepth 3 -type d | sed 's|^|  |'

        # Ask if user wants to replace current files
        read -p "Replace current files with restored backup? (y/N): " -n 1 -r
        echo ""

        if [[ $REPLY =~ ^[Yy]$ ]]; then
            restore_files "$restore_dir"
        else
            log_info "Files restored to: $restore_dir"
            log_info "You can manually copy the files you need"
        fi
    else
        log_error "Failed to extract backup"
        return 1
    fi
}

# Restore files to original locations
restore_files() {
    local restore_dir="$1"

    log_warning "Replacing current files with backup..."

    # Find the actual backup directory (inside the restore directory)
    local backup_content=$(find "$restore_dir" -mindepth 1 -maxdepth 1 -type d | head -1)

    if [[ -z "$backup_content" ]]; then
        log_error "Invalid backup structure"
        return 1
    fi

    # Backup current state before overwriting
    log_info "Creating safety backup of current state..."
    create_backup "pre_restore" "safety"

    # Restore providers
    if [[ -d "${backup_content}/providers" ]]; then
        log_info "Restoring providers..."
        for provider_backup in "${backup_content}/providers"/*; do
            if [[ -d "$provider_backup" ]]; then
                local provider=$(basename "$provider_backup")
                local target_dir="${PROVIDERS_DIR}/${provider}"

                # Restore artifacts
                if [[ -d "${provider_backup}/artifacts" ]]; then
                    rm -rf "${target_dir}/artifacts"
                    cp -r "${provider_backup}/artifacts" "${target_dir}/"
                fi

                # Restore result.json
                if [[ -f "${provider_backup}/result.json" ]]; then
                    cp "${provider_backup}/result.json" "${target_dir}/"
                fi

                log_success "  Restored ${provider}"
            fi
        done
    fi

    # Restore logs
    if [[ -d "${backup_content}/logs" ]]; then
        log_info "Restoring logs..."
        cp -r "${backup_content}/logs/"* "${LOGS_DIR}/" 2>/dev/null || true
    fi

    # Restore reports
    if [[ -d "${backup_content}/reports" ]]; then
        log_info "Restoring reports..."
        cp -r "${backup_content}/reports/"* "${REPORTS_DIR}/" 2>/dev/null || true
    fi

    log_success "Files restored successfully"
}

# List backups
list_backups() {
    echo -e "${CYAN}Available Backups:${NC}"
    echo "━━━━━━━━━━━━━━━━━━"

    if [[ -d "$ARCHIVE_DIR" ]]; then
        local count=0
        for backup in "$ARCHIVE_DIR"/*; do
            if [[ -f "$backup" ]]; then
                local filename=$(basename "$backup")
                local size=$(stat -f%z "$backup" 2>/dev/null || stat -c%s "$backup" 2>/dev/null)
                local modified=$(stat -f "%Sm" -t "%Y-%m-%d %H:%M" "$backup" 2>/dev/null || date -r "$backup" "+%Y-%m-%d %H:%M" 2>/dev/null)

                printf "  %-40s %10s  %s\n" "$filename" "$(format_bytes $size)" "$modified"
                ((count++))
            fi
        done

        if [[ $count -eq 0 ]]; then
            echo "  No backups found"
        else
            echo ""
            echo "Total: $count backups"
        fi
    else
        echo "  Backup directory not found"
    fi
}

# Clean old backups
clean_old_backups() {
    log_info "Cleaning old backups (retention: ${BACKUP_RETENTION_DAYS} days)..."

    local deleted=0

    if [[ -d "$ARCHIVE_DIR" ]]; then
        while IFS= read -r backup_file; do
            log_info "  Deleting: $(basename "$backup_file")"
            rm "$backup_file"
            ((deleted++))
        done < <(find "$ARCHIVE_DIR" -type f -mtime +"$BACKUP_RETENTION_DAYS")
    fi

    if [[ $deleted -gt 0 ]]; then
        log_success "Deleted $deleted old backup(s)"
    else
        log_info "No old backups to clean"
    fi
}

# Update backup registry
update_backup_registry() {
    local backup_name="$1"
    local archive_file="$2"

    if command -v jq &> /dev/null && [[ -f "${BACKUP_DIR}/.backup_metadata.json" ]]; then
        local size=$(stat -f%z "$archive_file" 2>/dev/null || stat -c%s "$archive_file" 2>/dev/null)
        local entry=$(cat <<EOF
{
  "name": "${backup_name}",
  "file": "${archive_file}",
  "size": ${size},
  "timestamp": "$(date -Iseconds)"
}
EOF
)
        local temp_file=$(mktemp)
        jq ".backups += [$entry]" "${BACKUP_DIR}/.backup_metadata.json" > "$temp_file"
        mv "$temp_file" "${BACKUP_DIR}/.backup_metadata.json"
    fi
}

# Verify backup integrity
verify_backup() {
    local backup_file="$1"

    log_info "Verifying backup integrity: $(basename "$backup_file")"

    if [[ ! -f "$backup_file" ]]; then
        log_error "Backup file not found"
        return 1
    fi

    # Check if encrypted
    if [[ "$backup_file" == *.gpg ]]; then
        log_info "Backup is encrypted"
        # Could verify GPG signature here if using signed backups
    fi

    # Test archive integrity
    if tar -tzf "$backup_file" &>/dev/null; then
        log_success "Backup integrity verified"
        return 0
    else
        log_error "Backup is corrupted or invalid"
        return 1
    fi
}

# Show backup statistics
show_statistics() {
    echo -e "${CYAN}Backup Statistics:${NC}"
    echo "━━━━━━━━━━━━━━━━━━"

    local total_backups=0
    local total_size=0

    if [[ -d "$ARCHIVE_DIR" ]]; then
        for backup in "$ARCHIVE_DIR"/*; do
            if [[ -f "$backup" ]]; then
                ((total_backups++))
                local size=$(stat -f%z "$backup" 2>/dev/null || stat -c%s "$backup" 2>/dev/null)
                total_size=$((total_size + size))
            fi
        done
    fi

    echo "Total backups: $total_backups"
    echo "Total size: $(format_bytes $total_size)"
    echo "Retention period: ${BACKUP_RETENTION_DAYS} days"
    echo "Encryption: ${ENCRYPTION_ENABLED}"
    echo ""

    # Show backup types distribution
    echo -e "${CYAN}Backup Types:${NC}"
    for type in full providers artifacts results configs incremental; do
        local count=$(find "$ARCHIVE_DIR" -name "*_${type}_*" 2>/dev/null | wc -l)
        [[ $count -gt 0 ]] && echo "  ${type}: ${count}"
    done
}

# Interactive menu
show_menu() {
    while true; do
        clear
        echo -e "${CYAN}╔════════════════════════════════════════════╗${NC}"
        echo -e "${CYAN}║        EmailGen Backup Manager             ║${NC}"
        echo -e "${CYAN}╚════════════════════════════════════════════╝${NC}"
        echo ""
        echo "1) Create full backup"
        echo "2) Create providers backup"
        echo "3) Create artifacts backup"
        echo "4) Create incremental backup"
        echo "5) List backups"
        echo "6) Restore backup"
        echo "7) Verify backup"
        echo "8) Clean old backups"
        echo "9) Show statistics"
        echo "0) Exit"
        echo ""

        read -p "Select option: " choice

        case $choice in
            1)
                create_backup "full"
                read -p "Press Enter to continue..."
                ;;
            2)
                create_backup "providers"
                read -p "Press Enter to continue..."
                ;;
            3)
                create_backup "artifacts"
                read -p "Press Enter to continue..."
                ;;
            4)
                create_backup "incremental"
                read -p "Press Enter to continue..."
                ;;
            5)
                list_backups
                read -p "Press Enter to continue..."
                ;;
            6)
                list_backups
                echo ""
                read -p "Enter backup name or path: " backup_id
                restore_backup "$backup_id"
                read -p "Press Enter to continue..."
                ;;
            7)
                list_backups
                echo ""
                read -p "Enter backup file to verify: " backup_file
                verify_backup "${ARCHIVE_DIR}/${backup_file}"
                read -p "Press Enter to continue..."
                ;;
            8)
                clean_old_backups
                read -p "Press Enter to continue..."
                ;;
            9)
                show_statistics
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
    init_backup_system

    case "${1:-}" in
        create|backup)
            shift
            create_backup "${1:-full}" "${2:-}"
            ;;
        restore)
            shift
            restore_backup "$@"
            ;;
        list|ls)
            list_backups
            ;;
        verify)
            shift
            verify_backup "$1"
            ;;
        clean)
            clean_old_backups
            ;;
        stats|statistics)
            show_statistics
            ;;
        menu)
            show_menu
            ;;
        help|--help|-h)
            cat <<EOF
EmailGen Backup & Restore Manager

Usage: $0 [command] [options]

Commands:
  create [type] [name]  Create backup (types: full, providers, artifacts, results, configs, incremental)
  restore <backup>      Restore from backup
  list                  List available backups
  verify <backup>       Verify backup integrity
  clean                 Clean old backups
  stats                 Show backup statistics
  menu                  Interactive menu
  help                  Show this help

Environment Variables:
  BACKUP_DIR            Directory for backups (default: ./backups)
  ARCHIVE_DIR           Directory for archives (default: ./archives)
  BACKUP_RETENTION_DAYS Days to keep backups (default: 30)
  ENCRYPTION_ENABLED    Enable GPG encryption (default: false)
  SANITIZE_ENV          Sanitize .env files (default: false)

Examples:
  $0 create full                    # Create full backup
  $0 create artifacts my_backup     # Create artifacts backup with custom name
  $0 restore emailgen_backup_full   # Restore backup
  $0 verify backup.tar.gz           # Verify backup integrity
  $0 clean                          # Remove old backups

EOF
            ;;
        *)
            if [[ -n "${1:-}" ]]; then
                log_error "Unknown command: $1"
                exit 1
            else
                show_menu
            fi
            ;;
    esac
}

# Run main
main "$@"