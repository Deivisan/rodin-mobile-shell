#!/bin/sh
# On DeiviHome or equivalent x86 build machine, without full Android checkout.
# Uses two exact ELF files from user's locally verified Vanilla system.img.
set -eu
: "${IMAGE:?Pinned Android Vanilla system.img required}" "${OUT:?Private output directory required}"
src=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
mkdir -p "$OUT"
cd "$OUT"; umask 077
echo "ba4da2882999bc09a63eab5f2b02a77cdce13df0b72b98fea58a4d7ccb125f4d  $IMAGE" | sha256sum -c -
debugfs -R 'dump /system/bin/init init.elf' "$IMAGE"
debugfs -R 'dump /system/lib64/bootstrap/libc.so libc-local.so' "$IMAGE"
printf '%s\n' '9f2795ad06ffd93c544ad5c9b41baf50147118dd6af9071ef72e8330ebcb0921  init.elf' '6aa289f3b6042793ccacd873ce3724dcaae240943112eec126f7be654f01e6cc  libc-local.so' | sha256sum -c -
readelf -W --dyn-syms init.elf | grep -q 'mknod@LIBC'
cc -Wall -Wextra -Werror -O2 -Dmknod=rodin_mknod_test -Dstatx=fake_statx -Dmknodat=fake_mknodat -D__errno=fake_errno -Dgetpid=fake_pid -Dgetuid=fake_uid -c "$src/bind-private-dev.c" -o test-bind-private-dev.o
cc -Wall -Wextra -Werror -O2 "$src/test-bind-private-dev.c" test-bind-private-dev.o -o test-bind-private-dev
./test-bind-private-dev
clang --target=aarch64-linux-android33 -fPIC -ffreestanding -fno-stack-protector -nostdlib -fvisibility=hidden -Wall -Wextra -Werror -O2 -isystem "${CROSS_UAPI:-/usr/aarch64-linux-gnu/include}" -shared -fuse-ld=lld -Wl,-z,defs,-z,now,-z,relro,-z,noexecstack,--build-id=sha1,--version-script="$src/bind-private-dev.map" -Wl,-soname,librodin_init_dev.so -o librodin_init_dev.so "$src/bind-private-dev.c" libc-local.so
readelf -h librodin_init_dev.so | grep -q AArch64
test "$(readelf -d librodin_init_dev.so | awk '/NEEDED/{print $NF}')" = '[libc.so]'
readelf --dyn-syms --wide librodin_init_dev.so | grep -q 'mknod@@LIBC'
readelf --dyn-syms --wide librodin_init_dev.so | grep -q 'statx@LIBC_R'
readelf --dyn-syms --wide librodin_init_dev.so | grep -q 'getpid@LIBC'
sha256sum librodin_init_dev.so
clang --version | head -1
ld.lld --version
