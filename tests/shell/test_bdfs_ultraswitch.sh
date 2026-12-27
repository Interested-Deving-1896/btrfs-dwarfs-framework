#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Isolated tests for the UltraSwitch-to-BDFS staging wrapper.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WRAPPER="${SCRIPT_DIR}/../../integrations/ultraswitch/bdfs-ultraswitch.sh"
TMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/bdfs-ultraswitch-test.XXXXXX")"
trap 'rm -rf -- "$TMP_ROOT"' EXIT
SOURCE="${TMP_ROOT}/source"
BIN="${TMP_ROOT}/bin"
LOG="${TMP_ROOT}/helper.log"
mkdir -p "$SOURCE" "$BIN"
# Verify the wrapper can locate the repository's bundled helper by default.
env -u BDFS_DEV_CMD bash "$WRAPPER" stage --source "$SOURCE" --name default-helper >/dev/null
cat > "${BIN}/bdfs-dev" <<'SH'
#!/usr/bin/env bash
printf '%s\n' "$@" >> "$BDFS_ULTRASWITCH_TEST_LOG"
SH
chmod +x "${BIN}/bdfs-dev"
export BDFS_DEV_CMD="${BIN}/bdfs-dev"
export BDFS_ULTRASWITCH_TEST_LOG="$LOG"
fail() { echo "FAIL: $*" >&2; exit 1; }
bash "$WRAPPER" stage --source "$SOURCE" --name phone-migration > /dev/null
[[ ! -s "$LOG" ]] || fail "dry-run invoked bdfs-dev"
bash "$WRAPPER" stage --source "$SOURCE" --name phone-migration --apply > /dev/null
grep -Fxq create "$LOG" || fail "create subcommand missing"
grep -Fxq -- --name "$LOG" || fail "--name option missing"
grep -Fxq phone-migration "$LOG" || fail "workspace name missing"
grep -Fxq -- --source "$LOG" || fail "--source option missing"
grep -Fxq "$SOURCE" "$LOG" || fail "canonical source path missing"
: > "$LOG"
bash "$WRAPPER" status > /dev/null
grep -Fxq list "$LOG" || fail "status did not call bdfs-dev list"
: > "$LOG"
if bash "$WRAPPER" stage --source "$SOURCE" --name '../unsafe' --apply >/dev/null 2>&1; then
    fail "unsafe workspace name was accepted"
fi
if bash "$WRAPPER" stage --source "${TMP_ROOT}/missing" --name safe --apply >/dev/null 2>&1; then
    fail "missing source directory was accepted"
fi
ln -s "$SOURCE" "${TMP_ROOT}/source-link"
for suffix in "" "/" "///"; do
    if bash "$WRAPPER" stage --source "${TMP_ROOT}/source-link${suffix}" --name safe --apply >/dev/null 2>&1; then
        fail "symlink source root was accepted with suffix '${suffix}'"
    fi
done
if bash "$WRAPPER" stage --source / --name safe --apply >/dev/null 2>&1; then
    fail "filesystem root was accepted"
fi
[[ ! -s "$LOG" ]] || fail "invalid input invoked bdfs-dev"
echo "PASS: UltraSwitch staging wrapper dry-run, apply, status and input guards"
