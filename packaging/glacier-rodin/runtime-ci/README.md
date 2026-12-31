# Glacier-Rodin CI: source-built Lipstick + Home, OBS reference

This supersedes the build recipe only, not the frozen #94/#148 evidence.
The prior workflow built Glacier Home's lipstick executable and consumed
the already-built Lipstick Qt6 library/plugin from OBS. It did not build
Lipstick itself. The new single manual ARM64 job compiles upstream Lipstick
1.8.0 fcaf60bf (library, actual QML plugin and required translations)
and Glacier Home 2.1 d155aea, with the six patch hashes from #148.

The OBS project advanced since #148: the newly observed signature is the
same project key (98F6048B3769B3BF5D746F141BCCAE7626E28283), but the signed
repomd/primary and ten locked packages differ. The 31 December 12:12 UTC
cohort file records both old/new versions; this is intentionally not a rewrite
of the earlier #148 runtime ownership profile. It locks the newly observed 37
Nemo dependency packages and requires Qt6.12.1, including the private ABI
required by Lipstick. The installed RPM cohort, repo metadata and actual .pc
versions are recorded. If repo metadata or versions move, the job fails
before compiling instead of silently accepting an upgraded ABI.

A source-built Lipstick stage lives in disposable CI DESTDIR. Its own .pc
is explicitly relocated to that stage for building Home, with the actual
headers and libdir checked. The Home linker trace must show the staged
library; newly exported topLevel() is checked with nm. Staged runtime
includes only source-built Home, Lipstick lib/plugin, their search/settings
modules and corresponding resources; no donor RPM, Qt/Mesa libs, /etc,
service or host config. AArch64 ELF and dynamic closure are checked in the
OBS container, rejecting fallback to installed donor liblipstick or
libglacierhomesearch. Payload checksums, full RPM receipt, logs and licenses
are retained.

**Status boundary:** result is an OBS/Tumbleweed ARM64 reference component
bundle, not an Arch Linux ARM package or complete standalone runtime. The
original binaries use /usr paths and require a private root/session; do not
copy to Rodin /usr. Native ALARM must rebuild Lipstick and missing Qt6 Nemo
providers against the exact installed ALARM/renderer cohort (see
packaging/glacier-source-profile/runtime-ownership.json). No host hardware
or Qt6 private-ABI cross-distro compatibility proven.

Manual job: workflow glacier-rodin.yml (one job build). Only the root
orchestrator dispatches it, observing the maximum of five simultaneous jobs.

CI 52982213627 source-built Lipstick lib/plugin/translations; only the root
install failed because an optional windowpixmapitem tool was not built.
Follow-up stages only the built src and plugin directories and includes
Lipstick pt_BR + engineering-English translations in the payload.
