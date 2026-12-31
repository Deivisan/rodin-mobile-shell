# Sourced INSIDE run_lipstick_link.sh, after mounting the reviewed image and
# running the ordinary link proof. Only a per-test session bus; no system bus,
# service activation, hardware, network, physical seat or display. Not Home.
mkdir -m 700 "$d/bus" "$d/xdg";chown rodin "$d/bus" "$d/xdg"
tr -d '-' </proc/sys/kernel/random/uuid > "$d/test-machine-id"; chmod 444 "$d/test-machine-id"
# Supply only the isolated run UID/GID, not /etc/passwd, group or machine-id of the phone.
printf 'sfprobe:x:%s:%s::/tmp:/bin/false\n' "$(id -u rodin)" "$(id -g rodin)" > "$d/test-passwd"
printf 'sfprobe:x:%s:\n' "$(id -g rodin)" > "$d/test-group"; chmod 444 "$d/test-passwd" "$d/test-group"
cat > "$d/bus-conf" <<CONF
<busconfig><type>session</type><listen>unix:path=$d/bus/probe</listen><auth>EXTERNAL</auth><policy context="default"><allow user="*"/><allow own="*"/><allow send_destination="*"/><allow receive_sender="*"/></policy></busconfig>
CONF
bus_pid='';child_pid=''
q_cleanup() {
    if [[ -n $child_pid ]]; then kill "$child_pid" 2>/dev/null || true; wait "$child_pid" 2>/dev/null || true;fi
    if [[ -n $bus_pid ]]; then kill "$bus_pid" 2>/dev/null || true; wait "$bus_pid" 2>/dev/null || true;fi
    rm -rf -- "$d/bus" "$d/xdg";rm -f -- "$d/bus-conf" "$d/qlog" "$d/test-machine-id" "$d/test-passwd" "$d/test-group";cleanup
}
trap q_cleanup EXIT
runuser -u rodin -- dbus-daemon --nofork --nopidfile --config-file="$d/bus-conf" > /dev/null 2>&1 & bus_pid=$!
for i in $(seq 1 30); do [[ -S "$d/bus/probe" ]] && break; sleep .05;done
test -S "$d/bus/probe"
platform=offscreen; render_opts=()
if [[ ${SF_RENDER_DIAG:-0} == 1 ]];then
    platform=minimalegl
    render_opts=(--setenv LD_PRELOAD /sf/lib/librodin_test_pbuffer.so --setenv EGL_PLATFORM surfaceless
                 --setenv LIBGL_DRIVERS_PATH /sf/dri --setenv GALLIUM_DRIVER softpipe --setenv LIBGL_ALWAYS_SOFTWARE 1
                 --setenv LP_NUM_THREADS 1 --setenv QSG_RENDER_LOOP basic --setenv DEBUG_COMPOSITOR_HANDOVER yes)
fi
cmd=(runuser -u rodin -- bwrap --unshare-all --die-with-parent --new-session --clearenv
     --ro-bind "$d/m" /sf --proc /proc --dev /dev --tmpfs /tmp
     --bind "$d/bus" /bus --bind "$d/xdg" /run/user --ro-bind "$d/test-machine-id" /etc/machine-id
     --ro-bind "$d/test-passwd" /etc/passwd --ro-bind "$d/test-group" /etc/group
     --ro-bind "$d/test-machine-id" /var/lib/dbus/machine-id
     --setenv QT_DEBUG_PLUGINS 1 --setenv QT_LOGGING_TO_CONSOLE 1 --setenv QT_FORCE_STDERR_LOGGING 1
     --setenv USER sfprobe --setenv HOME /tmp --setenv XDG_RUNTIME_DIR /run/user
     --setenv DBUS_SESSION_BUS_ADDRESS unix:path=/bus/probe --setenv DBUS_SYSTEM_BUS_ADDRESS unix:path=/bus/probe
     "${render_opts[@]}" --setenv QT_QPA_PLATFORM "$platform" --setenv QT_PLUGIN_PATH /sf/plugins --setenv QML2_IMPORT_PATH /sf/qml
     --chdir /sf -- "${l[@]}" /sf/simplecompositor)
# Bound heap/coredumps/time and CPU shares; no lingering native services.
ulimit -c 0
nice -n 10 timeout -k 1 8 "${cmd[@]}" > "$d/qlog" 2>&1 & child_pid=$!
probe=0
for i in $(seq 1 35);do
  if ! kill -0 "$child_pid" 2>/dev/null;then break;fi
  for sock in "$d"/xdg/wayland-*;do
    if [[ -S "$sock" ]] && runuser -u rodin -- env XDG_RUNTIME_DIR="$d/xdg" WAYLAND_DISPLAY="$sock" timeout 1 wayland-info 2>/dev/null | grep -F "'wl_compositor'" > /dev/null;then probe=1;break;fi
  done
  (( probe )) && break; sleep .15
done
set +e;wait "$child_pid"; rc=$?;set -e;child_pid=''
printf 'QPA diagnostic exit=%d wl_compositor_roundtrip=%d\n' "$rc" "$probe"
# No secrets in isolated services. Only sanitized diagnostic on stdout.
sed -E 's#(/tmp/sf-link-lab\.)[A-Za-z0-9]+#\1<temp>#g' "$d/qlog" | tail -36 || true
if (( probe == 0 ));then echo 'BLOCKED: no verified private wl_compositor socket; no frame/no gallery';fi
sample
if [[ ${SF_RENDER_DIAG:-0} == 1 ]];then
    grep -E 'GL_RENDERER|GL_READBACK_MATCH|Could not|Failed to|egl|EGL' "$d/qlog" | tail -16 || true
    if [[ -f "$d/xdg/observed.ppm" && ! -L "$d/xdg/observed.ppm" && $(stat -c %s "$d/xdg/observed.ppm") == 288015 ]];then
        echo "FRAME_SHA256=$(sha256sum "$d/xdg/observed.ppm" | cut -d' ' -f1)"
        printf 'FRAME_PPM_B64=';base64 -w0 "$d/xdg/observed.ppm";printf '\n'
    else echo 'NO_VERIFIED_FRAME';exit 11;fi
fi
(( probe == 1 )) || exit 10
