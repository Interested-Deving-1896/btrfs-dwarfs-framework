# BDFS Local Daemon Authentication Boundary

## Threat boundary

The BDFS userspace daemon has authority to access the BDFS control device and
launch filesystem, mount, BTRFS, DwarFS and helper operations. Its UNIX-domain
socket is therefore a privileged local control interface, not an ordinary
untrusted application API.

## Current default policy

- The daemon creates the control socket with mode 0600. The kernel control
  device is separately registered as a misc device with mode 0600, so direct
  `/dev/bdfs_ctl` ioctl access is root-only by default as well.
- Each accepted connection is authenticated with Linux SO_PEERCRED.
- The peer UID must equal the daemon's effective UID. The default systemd
  service runs as root, so the default deployment is root-peer-only.
- A development daemon intentionally run as an unprivileged account can be
  used only by processes running under that same UID.
- Missing or malformed peer credential evidence is denied.
- The socket filesystem mode is defense in depth; the kernel-supplied peer UID
  check is enforced independently after accept.

Group-based delegated access is intentionally not inferred from the socket's
GID or from membership in a generic group. Such support needs an explicit
command/resource authorization policy, separate read-only and mutating
capabilities, audit records, and negative tests. Do not relax the UID check to
make non-root access work.

## Relationship to UAAPI and FSA

A UAAPI passkey, JWT, OAuth token or remote identity assertion is not a
substitute for local kernel-authenticated peer identity. BDFS must still apply
local OS and filesystem authorization before privileged operations. FSA
provider tokens never authorize BDFS daemon commands.

## Verification requirements

The unprivileged unit suite checks that the SO_PEERCRED API returns the kernel
peer identity and that same-UID authorization allows only the daemon UID.
The production socket translation unit is also compiled in the unit-test build
so the getsockopt(SOL_SOCKET, SO_PEERCRED) enforcement path is compiler-checked.

This is an initial local-socket boundary, not a complete BDFS security
certification. Follow-up work must audit direct /dev/bdfs_ctl access, every
daemon command and ioctl, argument/path validation, job authorization,
service capabilities, install/upgrade ownership, and artifact signatures and
provenance. A same-UID local process is trusted by this default policy; hostile
code already executing under the daemon UID remains in scope for OS sandboxing
and least-privilege service design.
