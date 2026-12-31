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
python3 "$D/isolate.py" _upstream/src/panfrost/vulkan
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
strip --strip-unneeded dist/prefix/lib/libvulkan_panfrost.so
python3 "$D/audit-elf.py" dist/prefix/lib/libvulkan_panfrost.so >dist/receipts/abi.json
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
cd "$TOP/dist"
test "$(find prefix -type f | wc -l)" -eq 2
sha256sum prefix/panvk.json prefix/lib/libvulkan_panfrost.so > SHA256SUMS
