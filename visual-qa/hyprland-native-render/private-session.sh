#!/usr/bin/env bash
# To be invoked *only* by the Rodin owner/supervisor inside a fresh private mount namespace.
# Inputs: private staged bundle directory, QA scripts directory, previously nonexistent target
# in /run/ (tmpfs); recordings must be copied out after the unit has stopped.
set -euo pipefail
[[ $# == 3 && $EUID == 0 && $(uname -m) == aarch64 && $(hostname) == rodin-arch ]]
[[ "$(uname -r)" == 6.6.166-android15-8-maybe-dirty-rodin-arch1 ]]
tr '\0' '\n' </proc/device-tree/compatible |grep -qx 'mediatek,MT6899'
[[ $(readlink /proc/self/ns/mnt) != "$(readlink /proc/1/ns/mnt)" ]]
overlay=$(realpath -e "$1");qa=$(realpath -e "$2"); run=$3
[[ $run =~ ^/run/rodin-hypr-proof\.[A-Za-z0-9_-]+$ && ! -e "$run" ]]
[[ -r "$qa/session-gate.sh" && -r "$qa/capture-v0.py" && -d "$overlay/usr" ]]
p=/home/rodin/.local/share/rodin-mobile-lab
mkdir -m755 "$run";mkdir -m755 "$run"/{plasma,hypr,usr}
trap 'umount "$run/usr" 2>/dev/null||:;umount "$run/hypr" 2>/dev/null||:;umount "$run/plasma" 2>/dev/null||:' EXIT
mount -t erofs -o loop,ro,nosuid,nodev "$p/plasma-mobile-6.8.4-ci3-native/runtime.erofs" "$run/plasma"
mount -t erofs -o loop,ro,nosuid,nodev "$p/omarchy-mobile-native1/omarchy-combined.erofs" "$run/hypr"
mount -t overlay -o "ro,nosuid,nodev,lowerdir=$run/hypr/usr:$run/plasma/usr:/usr" overlay "$run/usr"
install -d -m700 -o 1001 -g990 "$run"/{home,runtime,result}
extra=()
if [[ -f "$qa/mobile-enable" ]];then
 lab="$p/omarchy-mobile-native1/qa3"
 test -d "$lab/qml"; test -d "$lab/settings"; test -r "$lab/readout.py"
 python3 "$lab/readout.py" "$run/result/readout.json"
 chown 1001:990 "$run/result/readout.json"; chmod 444 "$run/result/readout.json"
 extra=(--ro-bind "$lab" /tmp/omarchy-lab --bind "$run/result" /tmp/omarchy-result --setenv RODIN_OMARCHY_SHELL_QA 1)
 if [[ -e "$qa/profile/ACTIVE" ]];then
  # Profile comes from the supervisor's fixed, trusted stage. Expose individual
  # QML sources read-only, never mount another HOME, session bus, or hardware node.
  while IFS= read -r rel;do
   [[ $rel =~ ^(qml|settings|modules/OmarchyMobile|seed|seed/bin)/[[:alnum:]_.-]+$ && -f "$qa/profile/$rel" ]] || exit 72
   extra+=(--ro-bind "$qa/profile/$rel" "/tmp/omarchy-lab/$rel")
  done <"$qa/profile/paths"
  extra+=(--setenv LANG pt_BR.UTF-8 --setenv LC_ALL pt_BR.UTF-8)
 fi
fi
setpriv --reuid=1001 --regid=990 --clear-groups -- bwrap --clearenv --unshare-all --die-with-parent --new-session --uid 1001 --gid 990 \
 --ro-bind "$run/plasma" / --ro-bind "$run/usr" /usr --dev /dev --proc /proc --tmpfs /tmp --tmpfs /run --dev-bind /dev/udmabuf /dev/udmabuf \
 --ro-bind "$overlay" /tmp/hypr-candidate --ro-bind "$qa" /tmp/hypr-qa --bind "$run/runtime" /tmp/hypr-runtime --bind "$run/home" /home/lab --bind "$run/result" /tmp/hypr-result \
 --setenv PATH /usr/bin:/bin --setenv HOME /home/lab --setenv USER rodin --setenv LC_ALL C.UTF-8 --setenv XDG_RUNTIME_DIR /tmp/hypr-runtime \
 --setenv XDG_DATA_HOME /home/lab/.local/share --setenv XDG_CONFIG_HOME /home/lab/.config --setenv XDG_CACHE_HOME /home/lab/.cache --setenv XDG_SESSION_TYPE wayland \
 --setenv LIBGL_ALWAYS_SOFTWARE 1 --setenv LP_NUM_THREADS 1 "${extra[@]}" -- /usr/bin/bash /tmp/hypr-qa/session-gate.sh
