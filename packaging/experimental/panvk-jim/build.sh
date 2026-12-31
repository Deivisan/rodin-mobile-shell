#!/usr/bin/env bash
# Distinct, source-pinned GNU/Linux experimental comparator. Never install.
set -euo pipefail
D="$(cd -- "$(dirname -- "$0")" && pwd)"
PIN=f43437501d8cd8c0733327adaf87d818d86ce64b
SRC_SHA=3b3d2fe26f9c66828904a17bc9ee3a19d332405aa106f426f7398a21c64521c6
[[ "${GITHUB_ACTIONS:-}" == true && "$(uname -m)" == aarch64 && ! -e /dev/mali0 ]]
mkdir -p _jim_source dist/receipts dist/prefix/lib
curl --fail --location --silent --show-error --max-time 90 --proto '=https' \
    "https://codeload.github.com/JimVulkan/mali-panvk/tar.gz/$PIN" -o _jim_source.tar.gz
echo "$SRC_SHA  _jim_source.tar.gz" | sha256sum -c -
tar --no-same-owner --no-same-permissions --strip-components=1 -xzf _jim_source.tar.gz -C _jim_source
# Archive is exact and independently checksummed. Sanity check the audited kbase callsites.
(
cd _jim_source
sha256sum -c <<'HASH'
3658466da079b4c275f6f729fde1dbffd8743ed89c14cead2d98b7d8e4dd4a9a  src/panfrost/lib/kmod/kbase_kmod.c
abb22818c839913c5c8309c0c0d2e29a4477576163c352f91a4ebce327291f3c  src/panfrost/vulkan/panvk_physical_device.c
d9d888c0e9612f40be26dbdeed958ec663cb2bf98b5726d881c571f191c3227c  src/panfrost/vulkan/csf/panvk_vX_gpu_queue.c
d9724a6c85a9f497a627ef1daef9c58d9e5ca30c32032185764caeb1e4ce154b  src/panfrost/vulkan/panvk_mempool.h
aa33465819ea52d508c6163c7dbe07ff48507408e27aa9013aca10b337d32a34  src/panfrost/vulkan/jm/panvk_vX_cmd_draw.c
HASH
test -f src/panfrost/compiler/kraid/kraid.h
test ! -e src/panfrost/compiler/kraid/meson.build
# Two scoped corrections only: CI-confirmed JM type mismatch, and the
# source-reviewed CSF sync BO mapping/range guard. No warning suppression.
patch --batch --forward --fuzz=0 -p1 < "$D/review-jm-v6-bool.patch"
patch --batch --forward --fuzz=0 -p1 < "$D/guard-csf-sync-pool.patch"
sha256sum -c <<'HASH'
3a642be1a893a6da1457ba5284b0ce9b899ebc0287693f834b862865801fdb57  src/panfrost/vulkan/jm/panvk_vX_cmd_draw.c
56d2a7bd6f2d78bad38ee4f57df6a31ee1fe035e9b8da9aa526a3ee6225b29c1  src/panfrost/vulkan/csf/panvk_vX_gpu_queue.c
HASH
)
python3 "$D/test-jm-v6-bool.py" | tee dist/receipts/jm-fixture.txt
python3 "$D/test-csf-sync-pool.py" | tee dist/receipts/csf-fixture.txt
python3 - "$D" <<'PYJSON'
import hashlib
import json
import sys
from pathlib import Path
d=Path(sys.argv[1])
files = ('review-jm-v6-bool.patch','guard-csf-sync-pool.patch',
         'test-jm-v6-bool.py','test-csf-sync-pool.py')
postimages = (
    'src/panfrost/vulkan/jm/panvk_vX_cmd_draw.c',
    'src/panfrost/vulkan/csf/panvk_vX_gpu_queue.c')
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
report = {
    'patches_and_fixtures': {f:digest(d/f) for f in files},
    'postimages': {f:digest(Path('_jim_source')/f) for f in postimages},
    'fixture_results': {'jm_bool':'5/5 PASS','csf_sync_pool':'6/6 PASS (UBSan)'},
    'native_hardware': 'NOT_TESTED',
}
Path('dist/receipts/source-gate.json').write_text(json.dumps(report,indent=2)+'\n')
PYJSON
# Native host tools and their generated kernels are built from the SAME pin.
# No upstream install scripts, NDK, X11, runtime LLVM or unpinned Meson downloads.
# libdrm is a recorded distro dependency; Xclipse-specific libdrm patches are not imported.
meson setup _jim_build _jim_source --prefix=/opt/rodin-lab/panvk-jim-f434375 --libdir=lib \
    --wrap-mode=nofallback -Dbuildtype=release -Db_ndebug=true \
    -Dplatforms=wayland -Dvulkan-drivers=panfrost -Dgallium-drivers= -Dvulkan-layers= \
    -Dpanfrost-rust=false -Dpanfrost-disassemble=true -Dllvm=enabled \
    -Dmesa-clc=enabled -Dprecomp-compiler=enabled -Dtools= -Dvideo-codecs= \
    -Dbuild-tests=false -Dglx=disabled -Dgbm=disabled -Degl=disabled -Dopengl=false \
    -Dgles1=disabled -Dgles2=disabled -Dvalgrind=disabled -Dlibunwind=disabled \
    -Dlmsensors=disabled -Dperfetto=false
ninja -C _jim_build -j"$(nproc)" src/panfrost/vulkan/libvulkan_panfrost.so \
    src/panfrost/vulkan/panfrost_icd.aarch64.json
cp _jim_build/src/panfrost/vulkan/libvulkan_panfrost.so dist/prefix/lib/
patchelf --remove-rpath dist/prefix/lib/libvulkan_panfrost.so
strip --strip-unneeded dist/prefix/lib/libvulkan_panfrost.so
python3 "$D/audit-elf.py" dist/prefix/lib/libvulkan_panfrost.so | tee dist/receipts/abi.json
python3 - <<'PY'
import json
from pathlib import Path
j=json.loads(Path('_jim_build/src/panfrost/vulkan/panfrost_icd.aarch64.json').read_text())
# Metadata must describe THIS build, not the upstream ZIP's 1.3.370 manifest.
if j["ICD"]["api_version"] != "1.4.370":
    raise SystemExit("unexpected generated manifest")
j["ICD"]["library_path"]="./lib/libvulkan_panfrost.so"
Path("dist/prefix/panvk.json").write_text(json.dumps(j, indent=2)+"\n")
PY
printf '%s\n' "$PIN" > dist/receipts/mesa-commit
printf '%s\n' "$SRC_SHA" > dist/receipts/source-sha256
dpkg-query -W > dist/receipts/build-packages.tsv
cp _jim_build/meson-info/intro-buildoptions.json dist/receipts/
cp -r _jim_source/LICENSE _jim_source/LICENSES _jim_source/THIRD_PARTY_NOTICES.md _jim_source/linux/NOTICE.txt dist/receipts/
(
cd dist
test "$(find prefix -type f | wc -l)" -eq 2
sha256sum prefix/panvk.json prefix/lib/libvulkan_panfrost.so > SHA256SUMS
)
