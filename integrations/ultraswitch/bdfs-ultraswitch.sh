#!/usr/bin/env bash
# bdfs-ultraswitch — BDFS staging bridge for UltraSwitch device migrations.
# This staging-only bridge does not run UltraSwitch or perform device transfer.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BDFS_DEV_CMD="${BDFS_DEV_CMD:-${SCRIPT_DIR}/../../scripts/bdfs-dev.sh}"
info() { printf '[bdfs-ultraswitch] %s\n' "$*"; }
die()  { printf '[bdfs-ultraswitch] ERROR: %s\n' "$*" >&2; exit 1; }
usage() {
    cat <<'USAGE'
Usage:
  bdfs-ultraswitch stage --source DIR --name WORKSPACE [--apply]
  bdfs-ultraswitch status
Commands:
  stage   Plan a BDFS development workspace from an explicitly selected directory.
          No changes are made unless --apply is supplied.
  status  List existing BDFS development workspaces.
This bridge does not perform device-to-device transfer or backup restoration.
USAGE
}
cmd_stage() {
    local source="" source_check="" name="" apply=false
    while [[ $# -gt 0 ]]; do
        case "$1" in
            --source) [[ $# -ge 2 ]] || die "--source requires a directory"; source="$2"; shift 2 ;;
            --name) [[ $# -ge 2 ]] || die "--name requires a workspace name"; name="$2"; shift 2 ;;
            --apply) apply=true; shift ;;
            -h|--help) usage; return 0 ;;
            *) die "Unknown stage option: $1" ;;
        esac
    done
    [[ -n "$source" ]] || die "--source DIR is required"
    [[ -n "$name" ]] || die "--name WORKSPACE is required"
    # Bash treats a symlink followed by "/" as its target directory for -L.
    # Strip every trailing slash (except for filesystem root) before checking.
    source_check="$source"
    while [[ "$source_check" != "/" && "$source_check" == */ ]]; do
        source_check="${source_check%/}"
    done
    [[ ! -L "$source_check" ]] || die "Refusing a symlink source directory"
    [[ -d "$source" ]] || die "Source directory does not exist: $source"
    if [[ ! "$name" =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$ ]]; then
        die "Workspace name must be 1-64 safe characters (letters, digits, dot, underscore, hyphen)"
    fi
    source="$(cd -- "$source" && pwd -P)"
    [[ "$source" != "/" ]] || die "Refusing to stage the filesystem root"
    if ! command -v "$BDFS_DEV_CMD" >/dev/null 2>&1; then
        die "BDFS development helper not found: $BDFS_DEV_CMD"
    fi
    info "Source: $source"
    info "Target BDFS workspace: $name"
    info "Operation: bdfs-dev create (source remains in place)"
    if ! "$apply"; then
        info "Dry run only. Review the source and rerun with --apply to create the workspace."
        return 0
    fi
    "$BDFS_DEV_CMD" create --name "$name" --source "$source"
    info "BDFS workspace creation requested: $name"
    info "No device transfer or restore was performed."
}
cmd_status() {
    if ! command -v "$BDFS_DEV_CMD" >/dev/null 2>&1; then
        die "BDFS development helper not found: $BDFS_DEV_CMD"
    fi
    "$BDFS_DEV_CMD" list
}
command_name="${1:-}"
if [[ $# -gt 0 ]]; then shift; fi
case "$command_name" in
    stage) cmd_stage "$@" ;;
    status) cmd_status "$@" ;;
    -h|--help|"") usage ;;
    *) die "Unknown command: $command_name" ;;
esac
