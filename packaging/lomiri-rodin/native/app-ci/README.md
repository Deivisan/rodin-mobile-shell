# Native ARM64 AppLaunch + URLDispatcher provider cut

**Candidate, not a claim of successful build or Lomiri runtime.** CI is manual,
one job in a disposable ARM64 ALARM container (same pinned image/toolkit as
Click). Compiles actual AppLaunch 0.2.0-1 library + native GIR and the actual
URLDispatcher 0.1.5-3 client library; no app launch, URL dispatch, Click service,
Mir1/Mir2, QtMir, desktop/session installation or hardware test. URLDispatcher's
upstream pkg-config file intentionally reports ABI `0`, not release `0.1.5`.

Input reuse: Click run 52982311737, artifact 18336487448; exact stage tar
153156 bytes SHA d97f014ec0423960a9e80e543ecbb052d13e92e48c95e05b0437bc89b069f24f.
The existing API28 source + provider tar (cut fc0ff1917e7c176b64e3653fab1f225e6e1799f2)
392926 bytes SHA 47425eaab79d0e5c15c8239b793132700e917d7b639d9b2bd52071898a7da39d
must be supplied as `ci-inputs/lomiri-rodin-api28-arm64.tar.gz` in the manual
CI-only dispatch branch. Only the genuine GLib/C++ API core and headers are
extracted; no Qt5 stage or probe required. Both inputs hash checked; no token or
device material belongs in these archives.

Toolkit lock records actual ALARM AArch64 package archives and evidence of
provider ownership: zeitgeist-2.0.pc and headers; lttng-ust.pc, tracepoint.h and
lttng-gen-tp; libapparmor.pc/header; sqlite3.pc/header; systemd.pc; libcurl.pc/
header; gtest and cmake-extras for old CMake configure routines. Archives'
sizes/hashes were verified against the observed ALARM database. Installation
only occurs in disposable CI using normal pacman signature checks, then exact
version gate. Source input and on-host stage scripts remain reusable.

A successful candidate must produce real AArch64 ELF/version closure including
reused provider binaries and native C link probe and GIR import; source logs,
pinned recipes and source archives accompany the artifact. No protected system
lib, Mesa, host services, proprietary Sailfish AppSupport nor fake provider.

Remaining closure: real Click package database/hooks, AppLaunch daemon and
service policy, URLDispatcher service, Mir 2 and native QtMir, session ownership,
on-device capture. This step cannot substitute those or prove functional
Waydroid app windows.
