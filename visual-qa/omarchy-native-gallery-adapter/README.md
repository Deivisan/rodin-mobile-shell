# Omarchy Mobile — Rodin virtual gallery adapter

Scope: native AArch64 on Rodin, existing KWin 6.8.4 virtual software compositor, Quickshell 0.3.2 and pinned Cube-Oakley source 3887f8cd7439cd27974d2e0999fe1da9c1183869. **Not a Hyprland implementation.**

The QA IPC patch adds only calls to the existing HomeScreen/AppearancePage/PowerMenu functions and state readout; the real drawer, widgets, notifications, Settings and images come from the pinned Omarchy Mobile QML. The two upstream themes and widgets are loaded into a disposable private HOME. Keep the original asset licensing and exact upstream revision; avoid running the device installer. Scripts in bin/ adapt only private theme/preferences, expose a read-only battery snapshot (no inferred charging state), and actual /proc CPU/memory. Unsupported hardware controls intentionally remain absent. KWin Tile.js uses its actual window list and tiling operations in a **private** session; it does not fabricate Hyprland IPC.

The scripts are lab recipes, not a device installer. They assume the existing authenticated/staged EROFS images and a unique hardware lease. Run only on an authorized Rodin with scoped CPU quota, real sensor supervision, no Mali/DRM or DSI, no global config changes, no host HOME, no network and no fake lock credential. readout.py reads only known small passive files. The user-authorized 90°C test ceiling is not a kernel trip or thermal policy change. Do not reuse this threshold as evidence of safety for other workloads.

Source/license manifest is recorded in gallery evidence. The recipes are not a substitute for the full upstream source layout; QML and images are fetched by hash from the pinned sources.
