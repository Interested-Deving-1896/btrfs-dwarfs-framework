# Panther Lake / Xe3 validation profile

This profile records the host graphics stack for Intel Panther Lake systems
(including Core Ultra Series 3 and Arc B390 where present). It is an evidence
collector, not a GPU benchmark and not a driver installer.

## Collect a report

```sh
python3 scripts/panther-lake-inventory.py --output panther-lake-report.json
```

The collector is read-only and performs no network upload. Review the generated
JSON before sharing it: package versions, kernel configuration and PCI device
information can still reveal details about the host. Missing utilities are
reported as unavailable; they are not treated as successful tests.

## Validation matrix

Record each test as **PASS**, **FAIL**, **SKIP** (hardware/tool unavailable), or
**NOT RUN**. A skipped hardware test is never a pass.

| Area | Evidence |
|---|---|
| Device discovery | PCI vendor/device ID, bound driver, render node |
| Kernel | Kernel release/config, `xe` module metadata, firmware load |
| OpenGL | Mesa version and renderer from `glxinfo -B` |
| Vulkan | ICD/driver and device summary from `vulkaninfo --summary` |
| Media | VA-API decode/encode capabilities from `vainfo` |
| Desktop | Plasma/KWin Wayland and X11, multi-display, fractional scaling |
| Reliability | Boot, suspend/resume, GPU reset/recovery, repeated workloads |
| BDFS | BTRFS/DwarFS operations during graphics load; filesystem integrity |
| Performance | Matched baseline, benchmark version, power profile, thermals |

## Comparison requirements

Compare the same machine, BIOS, firmware, kernel configuration, Mesa, media
runtime, resolution, compositor, power profile and benchmark versions. Change
one software variable at a time when attributing a performance difference.
Record the exact kernel commit and package versions. Do not infer a gain from
Ubuntu version labels alone.

BDFS owns filesystem integration and reproducibility, not Intel's `xe` driver.
Keep Debian, Devuan and Ubuntu userspace/package differences explicit. Do not
enable experimental kernel parameters or bundle host-specific firmware by
default. Preserve stable/LTS paths; test newer stacks in an opt-in environment.
