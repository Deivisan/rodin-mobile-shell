#!/usr/bin/env bash
set -euo pipefail
D="$(cd -- "$(dirname -- "$0")" && pwd)"
TOP="$(pwd)"  # fresh Actions checkout
PIN=cf5d55b6f4c7cb38a7ba1c179568f5728896c7fc
[[ "$GITHUB_ACTIONS" == true && "$(uname -m)" == aarch64 && ! -e /dev/mali0 ]]
mkdir -p _upstream dist/receipts dist/prefix/lib
git -C _upstream init -q
git -C _upstream fetch -q --depth=1 https://github.com/Alhkxsj/mesa "$PIN"
git -C _upstream checkout --detach -q FETCH_HEAD
test "$(git -C _upstream rev-parse HEAD)" = "$PIN"
# Exact kbase platform detector uses access(path, F_OK) for the GED
# directories (not their writable nodes). Pin it rather than alter detection.
echo '8cb1392e06fda08e44bd8a70f7a4e2b2ce2c58b1dc0a89342ae2a78f49015ef9  _upstream/src/panfrost/lib/kmod/kbase_kmod.c' | sha256sum -c -
python3 "$D/isolate.py" _upstream/src/panfrost/vulkan
"$D/test-elf-gate.sh"
cc -Wall -Wextra -Werror -Wmissing-prototypes -O2 -c -I_upstream/src/panfrost/vulkan "$D/dvfs-noop.c" -o /tmp/dvfs-noop.o
test -z "$(nm -u /tmp/dvfs-noop.o)"
git -C _upstream diff --stat > dist/receipts/overlay.txt
meson setup _build _upstream --prefix=/opt/rodin-lab/panvk-cf5d55b --libdir=lib \
    -Dbuildtype=release -Dplatforms=wayland -Dgallium-drivers= -Dvulkan-drivers=panfrost \
    -Dpanfrost-kmds=kbase -Dpanfrost-rust=true -Dpanfrost-disassemble=true \
    -Dopengl=false -Dglx=disabled -Dgles1=disabled -Dgles2=disabled -Degl=disabled \
    -Dllvm=enabled -Dbuild-tests=false -Dvalgrind=disabled
ninja -C _build -j"$(nproc)" src/panfrost/vulkan/libvulkan_panfrost.so \
    src/panfrost/vulkan/panfrost_icd.aarch64.json
cp _build/src/panfrost/vulkan/libvulkan_panfrost.so dist/prefix/lib/
# A copied Meson build-tree DSO may contain a temporary lookup path.
# Record pre/post; the private bundle has no sibling helper DSOs.
python3 "$D/audit-elf.py" dist/prefix/lib/libvulkan_panfrost.so > dist/receipts/prestrip.json || true
patchelf --remove-rpath dist/prefix/lib/libvulkan_panfrost.so
strip --strip-unneeded dist/prefix/lib/libvulkan_panfrost.so
python3 "$D/audit-elf.py" dist/prefix/lib/libvulkan_panfrost.so | tee dist/receipts/abi.json
python3 - <<'PY'
from pathlib import Path
import json
j=json.loads(Path("_build/src/panfrost/vulkan/panfrost_icd.aarch64.json").read_text())
if not j["ICD"]["api_version"].startswith("1.4."):
    raise SystemExit("unexpected manifest version")
j["ICD"]["library_path"]="./lib/libvulkan_panfrost.so"
Path("dist/prefix/panvk.json").write_text(json.dumps(j,indent=2)+"\n")
PY
printf '%s\n' "$PIN" > dist/receipts/mesa-commit
dpkg-query -W > dist/receipts/build-packages.tsv
cp _build/meson-info/intro-buildoptions.json dist/receipts/
# Preserve source notices for this experimental CI artifact; never publish
# the upstream proprietary kernel, firmware or Android libraries.
cp -r _upstream/licenses dist/receipts/mesa-licenses
cp _upstream/docs/license.rst _upstream/docs/panvk-kbase/LICENSING.md dist/receipts/
(
  cd _upstream/subprojects
  find . -type f \( -iname 'license*' -o -iname 'copying*' -o -iname 'notice*' \) -exec cp --parents --target-directory="$TOP/dist/receipts" -- {} +
)
cd "$TOP/dist"
test "$(find prefix -type f | wc -l)" -eq 2
sha256sum prefix/panvk.json prefix/lib/libvulkan_panfrost.so > SHA256SUMS
