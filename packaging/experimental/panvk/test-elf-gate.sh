#!/usr/bin/env bash
# Static control fixtures on build PC or ARM CI. Never start an ICD.
set -euo pipefail
d=$(cd -- "$(dirname -- "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cc=${CC:-cc}
cat >"$tmp/icd.c" <<'C'
const char *fixture_marker = MARKER;
void *vk_icdGetInstanceProcAddr(void) { return (void*)0; }
unsigned vk_icdNegotiateLoaderICDInterfaceVersion(void) { return 0; }
C
build() {
  "$cc" -shared -fPIC -nostdlib -DMARKER="\"$1\"" "$tmp/icd.c" -o "$tmp/icd.so"
}
# Exact directory existence test is not a sign of a write. kbase_kmod.c is pinned.
build /sys/kernel/ged
python3 "$d/audit-elf.py" "$tmp/icd.so" > /dev/null
for bad in /sys/kernel/ged/hal/custom_boost_gpu_freq /proc/ged/hal PANVK_KBASE_DDR_BOOST; do
  build "$bad"
  if python3 "$d/audit-elf.py" "$tmp/icd.so" >/dev/null; then
    echo "FAIL: accepted policy marker $bad" >&2; exit 1
  fi
done
"$cc" -shared -fPIC -nostdlib -DMARKER='""' -Dvk_icdGetInstanceProcAddr=missing_fixture "$tmp/icd.c" -o "$tmp/icd.so"
if python3 "$d/audit-elf.py" "$tmp/icd.so" >/dev/null; then
  echo 'FAIL: accepted missing ICD entry point' >&2; exit 1
fi
echo 'PASS: ELF gate accepts benign fixture and rejects four invalid controls (no execution)'
