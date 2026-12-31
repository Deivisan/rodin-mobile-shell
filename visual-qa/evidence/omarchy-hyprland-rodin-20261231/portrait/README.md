# Omarchy Mobile on the real Hyprland child — portrait diagnostic

Tested on the actual Rodin, not QEMU. Same two authenticated ARM64 ELFs from CI run 52890187492. No DRI/Mali access, new driver, attribution to DSI, or GPU-accelerated performance claims.

- Hyprland reports WAYLAND-1, **540×960, scale 1, refresh 60 Hz**. Eight Omarchy layer namespaces appeared on that output (wallpaper, home, shade, status, drawer, back, back-right, navigation).
- QML IPC accepted real drawer-open and Settings navigation. Appearance state reports Tokyo Night. The Settings client is mapped, native Wayland (xwayland=false).
- KWin's software virtual parent provided the actual pixels. The child window remained offset; the Home/Drawer captures are clipped at the left of the parent's visible window. They are **diagnostic only**, not screenshots for the public curated gallery. Settings IPC state is valid evidence, but the Settings screenshot itself did not prove the appearance panel was visible; excluded.
- Unit finished successfully with MainPID=0. Parent/child private process group peaked around 493 MiB in the journal; maximum observed SoC 53.031°C, BMS 36.0°C. No FPS measurement.
- On the subsequent fit/screencopy trial, the child segfaulted and screenshot was completely black; quarantined that image and kept the negative result only. Separate presentation geometry from child screencopy in follow-up.

## Density/cutout policy
The tested output has 540 logical points across, **not yet the target ~500dp**. The physical 1220-pixel panel would require approximately 2.44 physical pixels per logical point for that target. This calculation is not a measured physical scaling result. A 500dp design profile and safe inset based on actual device/cutout geometry need separate validation. The virtual display has no measured cutout and does not invent a notch or top-bar inset. No changes to DSI mode, kernel, or physical display configuration.
