#!/usr/bin/env bash
# Run the isolated monitor QA. No install, physical DRM/input, or network access.
set -euo pipefail
if [[ $# != 2 && ( $# != 3 || ${3:-} != focus ) ]]; then
  printf 'Uso: %s ROOTFS_ARM64_DESCARTAVEL DIRETORIO_NOVO_DE_EVIDENCIA [focus]\n' "$0" >&2
  exit 2
fi
root=$(realpath -e -- "$1")
out=$(realpath -m -- "$2")
qa=$(dirname "$(realpath -- "$0")")
[[ $root != / && -f $root/.rodin-gnome-lab-rootfs && -d $root/qa && -d $root/lab && -x $root/usr/bin/gnome-shell ]] || {
  echo 'Recuso um rootfs sem marcador explícito do laboratório GNOME.' >&2; exit 2;
}
[[ ! -e $out && $out != "$root" && $out != "$root/"* && $out != "$qa" && $out != "$qa/"* ]] || {
  echo 'O diretório de evidência deve ser novo e independente.' >&2; exit 2;
}
mkdir -m 700 -- "$out"
exec timeout -k 3 180 bwrap --die-with-parent --new-session --unshare-all --uid 1000 --gid 1000 \
  --ro-bind "$root" / --ro-bind "$qa" /qa --bind "$out" /lab \
  --dev /dev --proc /proc --tmpfs /run --tmpfs /tmp --tmpfs /home \
  --clearenv --setenv PATH /usr/bin:/bin --setenv LANG C.UTF-8 \
  --setenv RODIN_GNOME_VISUAL 1 --setenv RODIN_GNOME_QA_SCENARIO "${3:-full}" -- /usr/bin/bash /qa/test-gnome-headless.sh
