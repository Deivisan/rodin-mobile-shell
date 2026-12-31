# KDE-Rodin components 6.8.4.r155-1 (private payload)
Four ELF candidates statically admitted against the exact historical Rodin rootfs.
No session loader, direct /usr replacement, system service, install script,
driver, Mesa provider or runtime claim. Requires the real existing
kde-rodin-runtime=6.8.4.r81-1. About Device is explicitly excluded from payload,
since matching stock KInfoCenter is absent. Do not treat this package as a
complete Plasma distribution or enable it in the r81 launcher.

Only three ownership roots:
- /usr/lib/kde-rodin-components/overlay/usr/...
- /usr/share/kde-rodin-components/ (manifest, original receipts and matching patches)
- /usr/share/licenses/kde-rodin-components/ (upstream license and asset attribution)

Regenerate a private staging directory (requires the preserved original two ZIPs,
two exact baseline receipts and checked-out source patches):
```
python stage.py ARTIFACT_DIRECTORY SOURCE_REPOSITORY kde-rodin-components-r155-stage
tar --sort=name --owner=0 --group=0 --numeric-owner --mtime='@1798704000' --zstd -cf kde-rodin-components-r155-stage.tar.zst kde-rodin-components-r155-stage
sha256sum kde-rodin-components-r155-stage.tar.zst
```
Archive SHA must be 49624fa1bc24af2fd59ffa273abe1d8741f8e7a0b513d44a6a2bab8c3c0ace00.
On Arch use a private makepkg config with CARCH=aarch64 (payload only; no target
binary is executed), isolated SRCDEST/PKGDEST/BUILDDIR, and fixed SOURCE_DATE_EPOCH.
For packaging-only tests, use makepkg --nodeps --noconfirm --cleanbuild; this does
not imply the exact runtime dependency is installed. Inspect package metadata
using pacman -Qip before any actual isolated installation. No global install
or automatic activation. New profile revision must independently verify both
the mounted rootfs and overlay package ownership before enabling any binds.

Native app loading, touch, DSI and private Mesa prefix remain NOT_TESTED.
