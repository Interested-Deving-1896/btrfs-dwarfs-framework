#!/usr/bin/env bash
# bdfs-ultraswitch — BDFS staging bridge for UltraSwitch device migrations.
#
# This is deliberately a staging-only bridge. It does not run UltraSwitch,
# enumerate devices, transmit data, restore backups, or delete source files.
#
# Usage:
#   bdfs-ultraswitch stage --source DIR --name WORKSPACE [--apply]
#   bdfs-ultraswitch status

set -euo pipefail

BDFS_CMD="${BDFS_CMD:-bdfs}"

info() { printf '[bdfs-ultraswitch] %s\n' "$*"; }
die()  { printf '[bdfs-ultraswitch] ERROR: %s\n' "$*" >&2; exit "${2:-1}"; }

usage() {
    cat <<'USAGE'
Usage:
  bdfs-ultraswitch stage --source DIR --name WORKSPACE [--apply]
  bdfs-ultraswitch status

Commands:
  stage   Plan a BDFS workspace snapshot from an explicitly selected directory.
          No changes are made unless --apply is supplied.
  status  List existing BDFS development workspaces.

The current UltraSwitch upstream is a prototype; this bridge does not perform
device-to-device transfer, backup restoration, or remote communication.
USAGE
}

cmd_stage() {
    local source="" name="" apply=false
    while [[ $# -gt 0 ]]; do
        case "$1" in
            --source)
                [[ $# -ge 2 ]] || die "--source requires a directory"
                source="$2"; shift 2 ;;
            --name)
                [[ $# -ge 2 ]] || die "--name requires a workspace name"
                name="$2"; shift 2 ;;
            --apply) apply=true; shift ;;
            -h|--help) usage; return 0 ;;
            *) die "Unknown stage option: $1" ;;
        esac
    done

    [[ -n "$source" ]] || die "--source DIR is required"
    [[ -n "$name" ]] || die "--name WORKSPACE is required"
    [[ ! -L "$source" ]] || die "Refusing a symlink source directory"
    [[ -d "$source" ]] || die "Source directory does not exist: $source"
    [[ "$name" =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$ ]] || \
        die "Workspace name must be 1-64 safe characters (letters, digits, dot, underscore, hyphen)"

    source="$(cd -- "$source" && pwd -P)"
    [[ "$source" != "/" ]] || die "Refusing to stage the filesystem root"

    command -v "$BDFS_CMD" >/dev/null 2>&1 || \
        die "BDFS command not found: $BDFS_CMD"

    info "Source: $source"
    info "Target BDFS workspace: $name"
    info "Operation: bdfs dev create (source remains in place)"
    if ! "$apply"; then
        info "Dry run only. Review the source and rerun with --apply to create the workspace."
        return 0
    fi

    "$BDFS_CMD" dev create "$name" --source "$source"
    info "BDFS workspace created: $name"
    info "No device transfer or restore was performed."
}

cmd_status() {
    command -v "$BDFS_CMD" >/dev/null 2>&1 || \
        die "BDFS command not found: $BDFS_CMD"
    "$BDFS_CMD" dev list
}

command_name="${1:-}"
if [[ $# -gt 0 ]]; then shift; fi
case "$command_name" in
    stage) cmd_stage "$@" ;;
    status) cmd_status "$@" ;;
    -h|--help|"") usage ;;
    *) die "Unknown command: $command_name" ;;
esac
