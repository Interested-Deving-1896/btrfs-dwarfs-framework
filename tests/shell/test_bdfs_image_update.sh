#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
#
# Verify boot-image signature policy cannot be bypassed by --no-gpg.
# All paths and external commands are redirected into a disposable directory.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
UPDATER="${REPO_ROOT}/boot/bdfs-image-update"
TMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/bdfs-image-update-test.XXXXXX")"
trap 'rm -rf -- "$TMP_ROOT"' EXIT

STUB_BIN="${TMP_ROOT}/bin"
BTRFS_ROOT="${TMP_ROOT}/btrfs"
CONF="${TMP_ROOT}/boot.conf"
IMAGE="${TMP_ROOT}/candidate.dwarfs"
OUTPUT="${TMP_ROOT}/updater.log"
GPG_LOG="${TMP_ROOT}/gpg-arguments.log"
KEYRING="${TMP_ROOT}/Trusted-Keys.GPG"

mkdir -p "${STUB_BIN}" "${BTRFS_ROOT}/images"
printf 'test image bytes\n' > "${IMAGE}"

# The test never invokes a real logger or dwarfsck.
cat > "${STUB_BIN}/logger" <<'SH'
#!/bin/sh
exit 0
SH
cat > "${STUB_BIN}/dwarfsck" <<'SH'
#!/bin/sh
exit 0
SH
cat > "${STUB_BIN}/gpg" <<'SH'
#!/bin/sh
printf '%s\n' "$@" > "$BDFS_TEST_GPG_LOG"
exit 0
SH
chmod +x "${STUB_BIN}/logger" "${STUB_BIN}/dwarfsck" "${STUB_BIN}/gpg"

run_updater() {
    env \
        PATH="${STUB_BIN}:${PATH}" \
        BDFS_CONF="${CONF}" \
        BDFS_BTRFS_PART="${BTRFS_ROOT}" \
        BDFS_REBOOT_FLAG="${TMP_ROOT}/reboot-required" \
        BDFS_TEST_GPG_LOG="${GPG_LOG}" \
        "${UPDATER}" "$@"
}

fail() {
    echo "FAIL: $*" >&2
    exit 1
}

# Case 1: --no-gpg must be rejected when the administrator requires GPG.
cat > "${CONF}" <<'CONF'
image_path = /images/system.dwarfs
require_gpg = 1
CONF

if run_updater --image "${IMAGE}" --no-gpg --dry-run >"${OUTPUT}" 2>&1; then
    fail "--no-gpg succeeded despite require_gpg=1"
fi
grep -Fq -- "--no-gpg is forbidden when require_gpg=1" "${OUTPUT}" \
    || fail "required-signature policy rejection message missing"
[[ ! -e "${BTRFS_ROOT}/images/system.new.dwarfs" ]] \
    || fail "updater copied an image before rejecting the bypass"
echo "PASS: --no-gpg cannot bypass require_gpg=1"

# Case 2: required GPG must also reject an update with no signature.
if run_updater --image "${IMAGE}" --dry-run >"${OUTPUT}" 2>&1; then
    fail "unsigned image succeeded despite require_gpg=1"
fi
if ! grep -Fq -- "GPG verification required but no signature file available" "${OUTPUT}"; then
    cat "${OUTPUT}" >&2
    fail "missing-signature rejection message missing"
fi
echo "PASS: require_gpg=1 rejects an unsigned image"

# Case 3: optional GPG may still be explicitly skipped when policy allows it.
cat > "${CONF}" <<'CONF'
image_path = /images/system.dwarfs
require_gpg = 0
CONF
run_updater --image "${IMAGE}" --no-gpg --dry-run >"${OUTPUT}" 2>&1 \
    || fail "--no-gpg should remain available when require_gpg=0"
grep -Fq -- "Dry run: image verified" "${OUTPUT}" \
    || fail "optional-GPG dry run did not complete"
echo "PASS: --no-gpg remains available when require_gpg=0"


# Case 4: case-sensitive config values must be preserved, including keyring paths.
touch "${KEYRING}"
cat > "${CONF}" <<CONF
image_path = /images/system.dwarfs
gpg_keyring = ${KEYRING}
require_gpg = 1
CONF
NEW_IMAGE="${BTRFS_ROOT}/images/system.new.dwarfs"
NEW_SHA256="${NEW_IMAGE}.sha256"
NEW_SIG="${NEW_IMAGE}.sig"
IMAGE_HASH="$(sha256sum "${IMAGE}" | awk '{print $1}')"
printf '%s  system.new.dwarfs\n' "${IMAGE_HASH}" > "${NEW_SHA256}"
: > "${NEW_SIG}"
run_updater --image "${IMAGE}" --dry-run >"${OUTPUT}" 2>&1 \
    || { cat "${OUTPUT}" >&2; fail "valid signed-image dry run failed"; }
grep -Fq -- "${KEYRING}" "${GPG_LOG}" \
    || fail "case-sensitive GPG keyring path was not preserved"
grep -Fq -- "would rotate to ${BTRFS_ROOT}/images/system.dwarfs" "${OUTPUT}" \
    || fail "case-sensitive image_path value was not preserved"
echo "PASS: boot.conf preserves case-sensitive paths and keyring values"


# Case 5: if the candidate rename fails, restore the previous active image.
# This case performs only file operations under TMP_ROOT; no BTRFS commands
# are run because snapshot_on_update is disabled.
CURRENT_IMAGE="${BTRFS_ROOT}/images/system.dwarfs"
PREV_IMAGE="${BTRFS_ROOT}/images/system.prev.dwarfs"
NEW_IMAGE="${BTRFS_ROOT}/images/system.new.dwarfs"
printf 'previous bootable image\n' > "${CURRENT_IMAGE}"
printf 'candidate image\n' > "${NEW_IMAGE}"
cat > "${STUB_BIN}/mv" <<'SH'
#!/bin/sh
if [ "$1" = "$BDFS_TEST_FAIL_MV_SOURCE" ]; then
    exit 73
fi
exec /bin/mv "$@"
SH
chmod +x "${STUB_BIN}/mv"
cat > "${CONF}" <<'CONF'
image_path = /images/system.dwarfs
require_gpg = 0
snapshot_on_update = 0
CONF
OLD_HASH="$(sha256sum "${CURRENT_IMAGE}" | awk '{print $1}')"
export BDFS_TEST_FAIL_MV_SOURCE="${NEW_IMAGE}"
if run_updater --image "${IMAGE}" --no-gpg >"${OUTPUT}" 2>&1; then
    fail "updater reported success after candidate rename was forced to fail"
fi
unset BDFS_TEST_FAIL_MV_SOURCE
RESTORED_HASH="$(sha256sum "${CURRENT_IMAGE}" | awk '{print $1}')"
[[ "${RESTORED_HASH}" = "${OLD_HASH}" ]] \
    || fail "previous active image was not restored byte-for-byte"
[[ -f "${NEW_IMAGE}" ]] || fail "failed candidate was unexpectedly removed"
[[ ! -e "${PREV_IMAGE}" ]] || fail "previous image was not restored from .prev"
[[ ! -e "${TMP_ROOT}/reboot-required" ]] \
    || fail "reboot-required flag was written despite failed rotation"
grep -Fq -- "previous active image restored" "${OUTPUT}" \
    || fail "recovery result was not reported"
echo "PASS: failed candidate rename restores the previous active image"

echo "5/5 boot-image signature and rotation tests passed"
