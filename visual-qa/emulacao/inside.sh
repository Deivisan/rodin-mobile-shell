#!/bin/bash
set -euo pipefail
ulimit -c 0
server= app=
clean() {
  if [[ -n "$app" ]]; then kill "$app" 2>/dev/null || :; fi
  if [[ -n "$server" ]]; then kill "$server" 2>/dev/null || :; fi
}
trap clean EXIT
export WLR_BACKENDS=headless WLR_RENDERER=pixman WLR_LIBINPUT_NO_DEVICES=1 WLR_HEADLESS_OUTPUTS=1
export LIBGL_ALWAYS_SOFTWARE=1 LP_NUM_THREADS=2 SDL_VIDEODRIVER=wayland SDL_AUDIODRIVER=dummy
export MESA_SHADER_CACHE_DISABLE=true
sway --config /qa/sway.conf > /results/sway.log 2>&1 &
server=$!
export SWAYSOCK=
shopt -s nullglob
for i in {1..30}; do
  kill -0 "$server"
  w=("$XDG_RUNTIME_DIR"/wayland-[0-9])
  s=("$XDG_RUNTIME_DIR"/sway-ipc*.sock)
  if (( ${#w[@]} == 1 && ${#s[@]} == 1 )); then
    export WAYLAND_DISPLAY=${w[0]##*/} SWAYSOCK=${s[0]}
    break
  fi
  sleep .4
done
test -n "$SWAYSOCK"
swaymsg -t get_outputs -r >/results/outputs.json
wayland-info >/results/wayland-info.log
! compgen -G '/dev/dri/*'
! compgen -G '/dev/input/*'
for name in "${@:-retroarch}" ; do
  case "$name" in retroarch|mgba|ppsspp) ;; *) exit 2 ;; esac
  if [[ "$name" = retroarch ]]; then
    cmd=(/usr/bin/retroarch --config /qa/retroarch.cfg --menu)
    id=retroarch
  elif [[ "$name" = mgba ]]; then
    cmd=(/usr/bin/retroarch --config /qa/retroarch.cfg --verbose -L /usr/lib/libretro/mgba_libretro.so /qa/rodin-gba-bars.gba)
    id=retroarch
  else
    p=$(command -v PPSSPPSDL || command -v ppsspp)
    cmd=("$p" --fullscreen)
    id=ppsspp
  fi
  "${cmd[@]}" >"/results/$name.log" 2>&1 &
  app=$!
  found=false
  for i in {1..48}; do
    kill -0 "$app" 2>/dev/null || break
    swaymsg -t get_tree -r >"/results/$name-tree.json"
    if grep -qiE "\"app_id\"[[:space:]]*:[[:space:]]*\"[^\"]*${id}[^\"]*\"" "/results/$name-tree.json"; then
      found=true
      break
    fi
    sleep .8
  done
  if [[ "$found" == true ]]; then
    if [[ "$name" = ppsspp ]]; then sleep 13; else sleep 2; fi
    timeout 18 grim -o HEADLESS-1 "/results/$name.png"
    printf '%s WAYLAND_WINDOW_AND_FRAME_CAPTURED\n' "$name"
  else
    printf '%s WINDOW_NOT_CONFIRMED\n' "$name"
  fi
  kill "$app" 2>/dev/null || :
  wait "$app" 2>/dev/null || :
  app=
done
