#!/usr/bin/bash
# Native isolated desktop bench. Called only after coordinated lease and local watchdog.
set -euo pipefail
base=$(dirname "$(realpath "$0")")
root=${1:?Plasma EROFS mounted}
union=${2:?Private usr overlay}
mode=${3:?hypr or qml}
result=${4:?Private run directory}
[[ $(id -u) == 1001 && $(id -g) == 990 && $(uname -m) == aarch64 ]]
[[ "$mode" == gallery3 ]] || exit 2; action=gallery.sh
[[ -r /dev/udmabuf && -w /dev/udmabuf ]]
exec nice -n 19 timeout -k 3 450 taskset -c 3 bwrap \
 --clearenv --unshare-all --die-with-parent --new-session --uid 1001 --gid 990 \
 --ro-bind "$root" / --ro-bind "$union" /usr --dev /dev --proc /proc --tmpfs /tmp --tmpfs /run \
 --dev-bind /dev/udmabuf /dev/udmabuf --ro-bind "$base" /tmp/omarchy-lab \
 --bind "$result" /tmp/omarchy-result --bind "$result/runtime" /lab-runtime --bind "$result/home" /home/lab \
 --setenv HOME /home/lab --setenv USER rodin --setenv PATH /home/lab/.local/bin:/usr/bin:/bin --setenv XDG_RUNTIME_DIR /lab-runtime \
 --setenv XDG_CONFIG_HOME /home/lab/.config --setenv XDG_DATA_HOME /home/lab/.local/share --setenv XDG_CACHE_HOME /home/lab/.cache \
 --setenv XDG_SESSION_TYPE wayland --setenv QT_QPA_PLATFORM wayland --setenv HYPRLAND_NO_SD_VARS 1 --setenv AQ_NO_KMS_REQUIREMENT 1 \
 --setenv LC_ALL C.UTF-8 --setenv QML_IMPORT_PATH /tmp/omarchy-lab/modules --setenv LIBGL_ALWAYS_SOFTWARE 1 --setenv LP_NUM_THREADS 1 \
 -- /bin/bash "/tmp/omarchy-lab/$action"
