# First native ALARM Click dependency lane (ARM64, no QtMir claim)

At the #150 checkpoint, real ARM64 private providers DeviceInfo, properties/
process, GSettings, API28 and QtSensors core are present, but Click,
AppLaunch, URLDispatcher and Mir2 remain missing. Building QtMir now would
either fail or require fake modules. This workflow targets the first missing
leg only.

The official ALARM core/extra/alarm metadata was read again on 31 December.
Vala 0.56.19-2, glib2-devel 2.90.3-1, libgee 0.20.8-1, json-glib 1.10.8-1,
GIR compiler 1.86.0-2, PyGObject 3.58.2-1, Autotools, intltool, dbus and
build tools are available. Toolkit lock records exact package SHA/versions;
glibc, libgcc/libstdc++, GLib, Gee, JSON-GLib and GIR versions equal the
earlier provider cohort. ALARM has no dbus-test-runner package by exact name.
The Docker Hub ARM64 manifest digest is pinned in the manual job, and
package signatures remain enabled. The recipe validates actual pacman
versions after provisioning an ephemeral CI container. Drift fails closed.

From original Debian source locks, verified by exact SHA:
* properties-cpp 0.0.4-1, real headers/.pc built and staged;
* dbus-test-runner 19.04.0-2, source-built libdbustest + runner and .pc;
* Click 0.5.2-13: uses upstream native valac/autotools lib/click target
  and builds the actual library, click.h, click-0.4.pc, Click-0.4.gir and
  typelib. Native ARM64 runs the C type-registration consumer and real
  PyGObject import of Click.DB. No generator stubs, no cross-GIR execution,
  no Python apt package manager installation.

Only the private prefix is staged, with collision and protected runtime
checks, exact native ELF/version-node closure and corresponding source
archives. No top-level Click Python packaging, install hooks, preload,
schroot, service, app launch, system D-Bus or hardware. DBusTest runner
--help exercises the real executable without starting a session. The
Click package root/config paths are private to the cohort.

A successful run unlocks libclick/dbustest build dependencies, not
Python Click package management or Android apps. Next: liblomiri-app-launch
with Click C ABI + Zeitgeist/GIO/DBus/JSON + API28 + properties, then
URLDispatcher (AppArmor/SQLite/dbustest). Only after those real providers
and Mir2 can QtMir build. No full Mir2/QtMir job dispatched here.
If current Vala/GCC/Autotools surfaces a source compatibility error, retain
the exact log and patch only that source; do not bypass configuration/GIR.

Workflow lomiri-click-providers.yml has one native ARM64 manual job. No
automatic workflow, no local compilation or device action.
