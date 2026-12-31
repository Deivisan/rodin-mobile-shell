#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
src=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd -P)
out=${1:?usage: build-canary.sh OUTPUT.gba}
clang --target=armv4t-none-eabi -nostdlib -fuse-ld=lld \
    -Wl,-Ttext=0x08000000,--oformat=binary "$src/rodin-gba-bars.S" -o "$out"
python3 - "$out" <<'PY'
import sys
from pathlib import Path
f = Path(sys.argv[1])
raw = bytearray(f.read_bytes())
assert 0xc0 < len(raw) < 32768 and raw[4:0xa0] == bytes(0x9c)
raw[0xa0:0xac] = b'RODINBARTEST'
raw[0xac:0xb0] = b'RDBT'
raw[0xb0:0xb2] = b'00'
raw[0xb2] = 0x96
raw[0xbd] = (-sum(raw[0xa0:0xbd])-0x19) & 255
assert ((sum(raw[0xa0:0xbe])+0x19) & 255) == 0
f.write_bytes(raw.ljust(32768, b'\0'))
PY
