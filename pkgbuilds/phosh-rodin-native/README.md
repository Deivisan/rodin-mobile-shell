# Phosh-Rodin native 0.59.0 ARM64 CI candidate
The pinned build workflow applies the integrated Phosh/Stevia patches (including
DT fallback, primary monitor and topbar, OSK BR, radio presence) before three
native Meson builds. The Phoc commit is checked explicitly; Phosh and Stevia
commits are checked by the existing profile apply script. Latest/custom builds
remain **upstream-only tar archives**, never classified as Rodin runtime.

Pinned mode now outputs two actual ALPM packages, not an overlay of /:
* `phosh-rodin-native-0.59.0-1-aarch64.pkg.tar.zst`: all three built runtimes,
  original upstream data/plugins and real distribution PAM policy.
* `phosh-rodin-profile-0.1.0-2-aarch64.pkg.tar.zst`: opt-in session, locale,
  BR settings, panel probe, defaults and lock art. Existing profile recipe,
  ALPM mode, dependent on the exact native package version and common contract.
  It is not the historical standalone bundle.

The runtime provides phosh/phoc/stevia and phosh-osk-provider only when the
actual binaries have been built and verified. It conflicts with the previously
installed stock names and Squeekboard (Stevia stock conflicts with it); no
automatic replacements or installation. PAM only ships the byte-exact file
from the ALARM 0.59.0-1 download verified by pacman and SHA-256
`103be52b6963bd6ec02138915347ecd8a508b7f5cd29a30772475c761814e4f1`.
This file references the distro system-local-login stack and is marked a
pacman backup; never bypass authentication. No other stock Phosh file or binary
is imported.

The dependency union was checked against the real ALARM extra.db
`2e21e65c2a21cbb9e12f0429898d8d67bf0a0f61f8fd600bfa41e9fa0b55dbf9`
(phoc 0.59.0-2, phosh and stevia 0.59.0-1; 68 unique dependencies before
replacing internal components and GPU providers). Named target GPU providers
`mesa-kbase-provider` and `rodin-libglvnd` are required, not stock Mesa.
The native buildroot may still need distro Mesa headers and binaries for
compilation/link QA. Preserve the upstream Xwayland capability in the
compiled build; the Rodin session explicitly disables it. Mobile Settings
is an optional distribution package, not one of the compiled three.

Before artifacts are published, the native ELF entry points and all staged
ELF classes/NEEDED dependencies are verified in the ARM CI buildroot. Actual
ALPM ownership is checked, the packages extracted into a disposable stage
and the canonical common producer staged **only for QA**. All existing
profile gates use this combined extraction, including ARM resources and
Stevia catalog. This proves build/packaging, not target GPU/PAM/session
operation. The common producer is not duplicated or published by this
workflow. Keep package artifacts pending actual empty-root ALPM solver with
the named providers and common package; buildroot linking alone is NOT
target ABI/closure proof. No device, seat or display is touched.

The output retains BUILDINFO, actual package list, index and package SHA256,
dependency inventory and profile/ownership gates. Local audit applied patches
to the three pinned real source trees and checked the dependency union and
synthetic negative gates; no ARM compilation was run locally.
