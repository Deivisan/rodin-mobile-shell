# Sourced INSIDE run_lipstick_link.sh, after mounting the reviewed image and
# running the ordinary link proof. Only a per-test session bus; no system bus,
# service activation, hardware, network, physical seat or display. Not Home.
mkdir -m 700 "$d/bus" "$d/xdg";chown rodin "$d/bus" "$d/xdg"
tr -d '-' </proc/sys/kernel/random/uuid > "$d/test-machine-id"; chmod 444 "$d/test-machine-id"
cat > "$d/bus-conf" <<CONF
<busconfig><type>session</type><listen>unix:path=$d/bus/probe</listen><auth>EXTERNAL</auth><policy context="default"><allow user="*"/><allow own="*"/><allow send_destination="*"/><allow receive_sender="*"/></policy></busconfig>
CONF
bus_pid='';child_pid=''
q_cleanup() {
    if [[ -n $child_pid ]]; then kill "$child_pid" 2>/dev/null || true; wait "$child_pid" 2>/dev/null || true;fi
    if [[ -n $bus_pid ]]; then kill "$bus_pid" 2>/dev/null || true; wait "$bus_pid" 2>/dev/null || true;fi
    rm -rf -- "$d/bus" "$d/xdg";rm -f -- "$d/bus-conf" "$d/qlog" "$d/test-machine-id";cleanup
}
trap q_cleanup EXIT
runuser -u rodin -- dbus-daemon --nofork --nopidfile --config-file="$d/bus-conf" > /dev/null 2>&1 & bus_pid=$!
for i in $(seq 1 30); do [[ -S "$d/bus/probe" ]] && break; sleep .05;done
test -S "$d/bus/probe"
cmd=(runuser -u rodin -- bwrap --unshare-all --die-with-parent --new-session --clearenv
     --ro-bind "$d/m" /sf --proc /proc --dev /dev --tmpfs /tmp
     --bind "$d/bus" /bus --bind "$d/xdg" /run/user --ro-bind "$d/test-machine-id" /etc/machine-id
     --setenv HOME /tmp --setenv XDG_RUNTIME_DIR /run/user
     --setenv DBUS_SESSION_BUS_ADDRESS unix:path=/bus/probe --setenv DBUS_SYSTEM_BUS_ADDRESS unix:path=/bus/probe
     --setenv QT_QPA_PLATFORM offscreen --setenv QT_PLUGIN_PATH /sf/plugins --setenv QML2_IMPORT_PATH /sf/qml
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
if (( probe == 0 ));then echo 'BLOCKED: no verified public wl_compositor socket; no frame/no gallery';fi
sample
