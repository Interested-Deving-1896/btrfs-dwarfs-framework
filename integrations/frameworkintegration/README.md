# KDE Framework Integration

BDFS integration metadata and build guidance for KDE's upstream
[Framework Integration](https://github.com/KDE/frameworkintegration) project.

This is an **optional desktop integration**, not a BDFS filesystem backend or a
dependency of the BDFS core. It improves Qt 6 application integration when the
application runs in a KDE Plasma workspace.

## Upstream ownership and source selection

- Canonical upstream: [KDE/frameworkintegration](https://github.com/KDE/frameworkintegration)
- KDE Invent mirror: https://invent.kde.org/frameworks/frameworkintegration
- Pinned source revision: `7cb3ed9b314536a85a3f92b05472af6c2fd326cb`
- Upstream version at the reviewed revision: `6.33.0`
- Machine-readable pin and qualification state: [source.lock.json](source.lock.json)

The supplied [Interested-Deving-1896/frameworkintegration fork](https://github.com/Interested-Deving-1896/frameworkintegration)
was inspected but is behind the KDE upstream revision above. Do not build from
that fork until it has been synchronized, compared, and reviewed. BDFS tracks
KDE as the canonical source; the user fork is a downstream mirror/candidate,
not a replacement for KDE ownership.

This directory intentionally contains integration metadata and BDFS guidance,
not a copied or modified KDE source tree. Keep upstream code, history, tests,
copyright notices, per-file SPDX identifiers, and the upstream `LICENSES/`
directory intact when acquiring source.

## Components and BDFS role

| Upstream component | Function | BDFS integration role |
|---|---|---|
| `KF6Style` / `KStyle` | Qt style integration with Plasma settings, activation behavior and themed icons | Desktop package for Qt applications |
| `FrameworkIntegrationPlugin` | Adds KDE Frameworks integration features, including remembered KMessageBox answers | Runtime plugin shipped with the matching KDE Frameworks stack |
| KPackage install handlers | AppStream and KDE New Stuff package installation handlers | Optional desktop package feature; keep disabled in minimal/headless images |

BDFS should consume this as a versioned package in a KDE Plasma userspace
profile. It must not be injected into headless/server profiles by default, and
BDFS core must continue to work when this integration is absent.

## Build prerequisites

The pinned upstream CMake project declares these minimum versions:

- CMake 3.30
- Extra CMake Modules (ECM) 6.32.0
- Qt 6.10.0 (Gui and Widgets)
- KDE Frameworks dependencies at 6.32.0: Config, ColorScheme, IconThemes,
  Notifications, WidgetsAddons
- With KPackage install handlers enabled (upstream default): NewStuffCore,
  Package, and I18n; PackageKitQt6 and AppStreamQt are optional discoveries.

Resolve these dependencies from the target distribution's signed package
repositories or a separately qualified KDE Frameworks build. Do not mix
incompatible Qt/KF ABI generations in one root filesystem.

## Build and stage

Run these commands from a clean checkout of the pinned upstream source, inside
the target distro build environment:

```sh
git clone https://github.com/KDE/frameworkintegration.git
cd frameworkintegration
git checkout 7cb3ed9b314536a85a3f92b05472af6c2fd326cb

cmake -S . -B build \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX=/usr \
  -DBUILD_TESTING=ON \
  -DBUILD_KPACKAGE_INSTALL_HANDLERS=ON

cmake --build build --parallel
ctest --test-dir build --output-on-failure
DESTDIR="$PWD/stage" cmake --install build
```

For minimal or headless profiles, set
`-DBUILD_KPACKAGE_INSTALL_HANDLERS=OFF` unless the profile explicitly needs
those handlers. This does not remove the KF6Style or framework integration
plugin targets.

The commands above describe the upstream build; they are not a claim that this
revision has been built or tested by BDFS. The BDFS package adapter must later
translate the staged install into distro-native packages, record the complete
dependency closure, and run package and runtime checks in each supported
distribution/release/architecture tuple.

## Qualification gates

1. Verify the pinned commit against KDE upstream and record its provenance.
2. Preserve and review the upstream per-file license metadata and notices.
3. Build in clean Debian, Devuan, and Ubuntu KDE Plasma environments for each
   supported release and architecture; do not infer compatibility from a
   successful build on one host.
4. Run upstream tests and package-file/ABI checks.
5. Install into a disposable BDFS-managed Plasma root and verify Qt style
   settings, plugin discovery, icon/theme behavior, and KPackage handler
   behavior where enabled.
6. Verify upgrades, removal, rollback, and coexistence with the distro's
   matching Qt/KF packages.
7. Promote the integration from source-pinned to qualified only after evidence
   is recorded and an operator explicitly enables it for a target profile.

No live host packages were installed, no system settings were changed, and no
production desktop was modified while preparing this integration.
