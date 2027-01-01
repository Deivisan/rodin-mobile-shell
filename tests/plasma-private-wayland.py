#!/usr/bin/env python3
"""Real AF_UNIX listener and private activation fixtures; no graphical app."""
import ctypes
import errno
import stat
from types import SimpleNamespace
from unittest.mock import patch
import json
import os
from pathlib import Path
import runpy
import socket
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PROOF = ROOT / "tools/plasma-private-wayland.py"
ACT = ROOT / "tools/plasma-private-activation-env.sh"
VLC = ROOT / "packaging/experimental/vlc/qt-profile/vlc-rodin"
M = runpy.run_path(str(PROOF))
WRAP = runpy.run_path(str(VLC))


def expect_error(call, why):
    try:
        call()
    except (ValueError, OSError) as e:
        assert why in str(e), e
    else:
        raise AssertionError("untrusted listener accepted")


def pending(call):
    try:
        call()
    except M["Pending"]:
        return
    raise AssertionError("unready listener accepted")


def live_sockets():
    libc = ctypes.CDLL(None, use_errno=True)
    save = Path("/proc/self/comm").read_text().strip()
    # Test only: a minimal process with real sockets exercises the same
    # pathname/inode/FD proof. It is not KWin, VLC, Telegram or a GUI.
    assert libc.prctl(15, ctypes.c_char_p(b"kwin_wayland"), 0, 0, 0) == 0
    try:
        pid = os.getpid()
        start = M["server_identity"](pid)[1]
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            parent = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            parent.bind(str(root / "parent-wayland"))
            parent.listen(1)
            resolve = lambda: M["listener_name"](pid, start, root)
            pending(resolve)
            for name in M["NAMES"]:
                s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                path = root / name
                s.bind(str(path))
                pending(resolve)  # bind is not listen
                s.listen(1)
                assert resolve() == name
                # KWin's clients can connect before the readiness probe. The
                # queued and accepted server-side sockets share its pathname,
                # but only s has the listening flag.
                client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                client.connect(str(path))
                assert resolve() == name
                accepted, _ = s.accept()
                assert resolve() == name
                accepted.close()
                client.close()
                argv, env = WRAP["prepare"]([], {"WAYLAND_DISPLAY": name,
                    "XDG_RUNTIME_DIR": str(root)})
                assert "--wl-display=" + str(path) in argv
                assert env["WAYLAND_DISPLAY"] == str(path)
                expect_error(lambda: M["listener_name"](pid, start + "0", root),
                             "start time differs")
                root.chmod(0o755)
                expect_error(resolve, "runtime must")
                root.chmod(0o700)
                expect_error(lambda: WRAP["prepare"]([], {"WAYLAND_DISPLAY": name,
                    "XDG_RUNTIME_DIR": str(root), "WAYLAND_SOCKET": ""}), "herdado")
                if name == "wayland-0":
                    alias = root / "rodin-plasma-dsi"
                    alias.symlink_to(path)
                    expect_error(resolve, "ambiguous")
                    expect_error(lambda: WRAP["prepare"]([], {"WAYLAND_DISPLAY": alias.name,
                        "XDG_RUNTIME_DIR": str(root)}), "sem socket")
                    alias.unlink()
                    other = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                    other.bind(str(alias))
                    other.listen(1)
                    expect_error(resolve, "ambiguous")
                    other.close()
                    alias.unlink()
                # A different process with the same comm but no listener FD
                # is not the owner of this namespace-wide /proc/net/unix row.
                child = subprocess.Popen([sys.executable, "-c",
                    "import ctypes,time; ctypes.CDLL(None).prctl(15,b'kwin_wayland',0,0,0);"
                    "print('ready',flush=True);time.sleep(20)"],
                    stdout=subprocess.PIPE, text=True)
                try:
                    assert child.stdout.readline().strip() == "ready"
                    st = M["server_identity"](child.pid)[1]
                    expect_error(lambda: M["listener_name"](child.pid, st, root),
                                 "not held by the child")
                finally:
                    child.terminate()
                    child.wait(timeout=3)
                    child.stdout.close()
                s.close()
                path.unlink()

            # Parent itself cannot become an approved display via a hardlink
            # or even a single symlink at an allowed basename.
            alias = root / "rodin-plasma-dsi"
            os.link(root / "parent-wayland", alias)
            expect_error(resolve, "parent socket")
            alias.unlink()
            alias.symlink_to(root / "parent-wayland")
            expect_error(resolve, "not an owned real socket")
            alias.unlink()
            (root / "wayland-1").touch()
            expect_error(resolve, "unexpected Wayland")
            parent.close()
    finally:
        assert libc.prctl(15, ctypes.c_char_p(save.encode()), 0, 0, 0) == 0
    print("PASS real listeners: named/fallback, bind-not-listen, PID/start/FD owner, runtime, ambiguity, parent aliases and inherited FD rejected; same unmodified VLC guard")


LISTENER = """import ctypes,socket,sys,time
assert ctypes.CDLL(None).prctl(15,b'kwin_wayland',0,0,0)==0
socks=[]
for name in ('parent-wayland',sys.argv[1]):
    s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
    s.bind('/lab-runtime/'+name)
    s.listen(1)
    socks.append(s)
time.sleep(20)
"""

SERVICE = """import json,os,time
from gi.repository import Gio,GLib
keys=('WAYLAND_DISPLAY','QT_QPA_PLATFORM','XDG_RUNTIME_DIR','QSG_RHI_BACKEND','XDG_SESSION_TYPE')
with open('/lab-runtime/activated.json','w') as f:
    json.dump({k:os.environ.get(k) for k in keys},f)
conn=Gio.bus_get_sync(Gio.BusType.SESSION,None)
conn.call_sync('org.freedesktop.DBus','/org/freedesktop/DBus','org.freedesktop.DBus','RequestName',
               GLib.Variant('(su)',('org.rodin.QA.Activation',0)),GLib.VariantType('(u)'),
               Gio.DBusCallFlags.NONE,2000,None)
time.sleep(.3)
"""

BUS_CONFIG = """<busconfig>
 <type>session</type>
 <listen>unix:path=/lab-runtime/plasma-bus</listen>
 <auth>EXTERNAL</auth>
 <servicedir>/lab-runtime/services</servicedir>
 <policy context="default"><allow own="*"/><allow send_destination="*"/><allow receive_sender="*"/></policy>
</busconfig>
"""


def activated(name):
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        runtime = base / "runtime"
        runtime.mkdir(mode=0o700)
        services = runtime / "services"
        services.mkdir()
        (services / "org.rodin.QA.Activation.service").write_text(
            "[D-BUS Service]\nName=org.rodin.QA.Activation\nExec=/usr/bin/python3 /lab-fixture-service.py\n")
        (runtime / "bus.conf").write_text(BUS_CONFIG)
        # Private activation fixture does not depend on the host machine ID.
        machine_id=base/"machine-id"; machine_id.write_text("a"*32+"\n")
        lf, sf = base / "listener.py", base / "service.py"
        lf.write_text(LISTENER)
        sf.write_text(SERVICE)
        script = r"""
export DBUS_SESSION_BUS_ADDRESS=unix:path=/lab-runtime/plasma-bus
bus=$(dbus-daemon --config-file=/lab-runtime/bus.conf --fork --print-pid)
server=
trap '[[ -z $server ]] || { kill "$server" 2>/dev/null || :; wait "$server" 2>/dev/null || :; }; kill "$bus" 2>/dev/null || :' EXIT
python3 /lab-fixture-listener.py "$1" & server=$!
start=$(python3 /lab-private-wayland.py start "$server")
listener=
for _ in {1..30}; do
    if listener=$(python3 /lab-private-wayland.py resolve "$server" "$start"); then break
    else [[ $? == 3 ]] || exit 3; fi
    sleep .05
done
[[ $listener == "$1" ]]
export WAYLAND_DISPLAY="$listener" QT_QPA_PLATFORM=wayland QSG_RHI_BACKEND=opengl
! WAYLAND_SOCKET='' bash /lab-activate-env.sh "$server" "$start"
! WAYLAND_DISPLAY=parent-wayland bash /lab-activate-env.sh "$server" "$start"
! DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/999/bus bash /lab-activate-env.sh "$server" "$start"
! bash /lab-activate-env.sh "$server" "${start}0"
bash /lab-activate-env.sh "$server" "$start"
busctl --timeout=5 --address="$DBUS_SESSION_BUS_ADDRESS" call org.freedesktop.DBus /org/freedesktop/DBus org.freedesktop.DBus StartServiceByName su org.rodin.QA.Activation 0
"""
        # One real private daemon and one test-only activation service. Their
        # environment is the original Telegram regression contract, not a
        # launch or acceptance of Telegram.
        cmd = ["bwrap", "--die-with-parent", "--unshare-pid", "--tmpfs", "/",
               "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib",
               "--symlink", "usr/lib64", "/lib64", "--symlink", "usr/bin", "/bin",
               "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
               "--dir", "/etc", "--ro-bind", str(machine_id), "/etc/machine-id",
               "--dir", "/home", "--dir", "/home/lab",
               "--bind", str(runtime), "/lab-runtime",
               "--ro-bind", str(PROOF), "/lab-private-wayland.py",
               "--ro-bind", str(ACT), "/lab-activate-env.sh",
               "--ro-bind", str(lf), "/lab-fixture-listener.py",
               "--ro-bind", str(sf), "/lab-fixture-service.py",
               "--clearenv", "--setenv", "PATH", "/usr/bin:/bin",
               "--setenv", "HOME", "/home/lab", "--setenv", "XDG_RUNTIME_DIR", "/lab-runtime",
               "--", "/usr/bin/bash", "-euc", script, "fixture", name]
        result = subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=15)
        assert "PRIVATE_ACTIVATION_ENV_READY" in result.stdout, result
        env = json.loads((runtime / "activated.json").read_text())
        assert env == {"WAYLAND_DISPLAY": name, "QT_QPA_PLATFORM": "wayland",
                       "XDG_RUNTIME_DIR": "/lab-runtime", "QSG_RHI_BACKEND": "opengl",
                       "XDG_SESSION_TYPE": "wayland"}, env
        assert not (runtime / "rodin-plasma-dsi").is_symlink()
        print("PASS real private DBus activation fixture:", name, env)


def offline_cases():
    # Only the stat of each socket is modeled. The proc text, FD symlinks,
    # directory mode, path existence, exact-ID selection and parser are real
    # filesystem fixtures; none of these fixtures is a real listening socket.
    with tempfile.TemporaryDirectory() as tmp:
        rt = Path(tmp) / "runtime"; rt.mkdir(mode=0o700)
        proc = Path(tmp) / "proc"; pid = 1200; start = "321"
        p = proc / str(pid); (p / "net").mkdir(parents=True); (p / "fd").mkdir()
        (p / "stat").write_text(f"{pid} (kwin_wayland) S " + " ".join(["0"]*18+[start]))
        (p / "fd/4").symlink_to("socket:[987]")

        def info(ino):
            return SimpleNamespace(st_dev=7, st_ino=ino, st_uid=os.geteuid(),
                                   st_mode=stat.S_IFSOCK | 0o600)

        (rt / "parent-wayland").touch()
        synthetic = {"parent-wayland": info(100)}
        proof_globals = M["listener_name"].__globals__
        with patch.dict(proof_globals, {"socket_stat": lambda path: synthetic[path.name]}):
            resolve = lambda: M["listener_name"](pid, start, rt, proc)
            pending(resolve)
            for name in M["NAMES"]:
                path = rt/name; path.touch(); synthetic[name] = info(101)
                row = f"000: 00000002 00000000 00010000 0001 01 987 {path}\n"
                net = p / "net/unix"; net.write_text(row)
                assert resolve() == name
                # Linux unix_stream_connect copies the listener's address.
                # unix_seq_show exposes queued/accepted/closing connections
                # under that same path, without __SO_ACCEPTCON.
                queued = f"000: 00000002 00000000 00000000 0001 02 0 {path}\n"
                accepted = f"000: 00000003 00000000 00000000 0001 03 988 {path}\n"
                closing = f"000: 00000002 00000000 00000000 0001 04 0 {path}\n"
                (p / "fd/5").symlink_to("socket:[988]")
                net.write_text(accepted + row + queued + closing)
                assert resolve() == name
                net.write_text(queued + accepted + closing)
                pending(resolve)  # owned accepted FD alone is not listening
                net.write_text(row + accepted + row.replace("987", "989"))
                expect_error(resolve, "ambiguous socket inode")
                net.write_text(row + accepted + row.replace("00010000", "00000000")
                               .replace("987", "989"))
                expect_error(resolve, "ambiguous socket inode")  # distinct bound socket
                net.write_text(accepted + row); (p / "fd/4").unlink()
                expect_error(resolve, "not held by the child")
                (p / "fd/4").symlink_to("socket:[987]")
                (p / "fd/5").unlink()
                net.write_text(row)
                statfile=p/"stat"; oldstat=statfile.read_text()
                statfile.write_text(oldstat.replace("kwin_wayland", "notkwin"))
                pending(resolve); statfile.write_text(oldstat)
                net.write_text(row.replace("00010000", "00000000"))
                pending(resolve)
                net.write_text(row.replace("0001 01", "0002 01"))
                expect_error(resolve, "not a bound stream socket")
                net.write_text(row+row)
                expect_error(resolve, "ambiguous socket inode")
                net.write_text(row); (p/"fd/4").unlink()
                expect_error(resolve, "not held by the child")
                (p/"fd/4").symlink_to("socket:[987]")
                other = rt/next(n for n in M["NAMES"] if n!=name); other.touch()
                expect_error(resolve, "ambiguous child sockets"); other.unlink()
                synthetic[name]=synthetic["parent-wayland"]
                expect_error(resolve, "parent socket"); synthetic[name]=info(101)
                expect_error(lambda: M["listener_name"](pid, "999", rt, proc), "start time differs")
                rt.chmod(0o755)
                expect_error(resolve, "runtime must"); rt.chmod(0o700)
                assert resolve() == name
                path.unlink()
                del synthetic[name]
            (rt/"wayland-1").touch()
            expect_error(resolve, "unexpected Wayland")
        # Actual production lstat, with no synthetic socket metadata.
        regular=rt/"regular"; regular.touch()
        expect_error(lambda: M["socket_stat"](regular), "not an owned real socket")
        alias=rt/"alias"; alias.symlink_to(regular)
        expect_error(lambda: M["socket_stat"](alias), "not an owned real socket")
        expect_error(lambda: WRAP["prepare"]([], {"WAYLAND_DISPLAY":"alias",
                    "XDG_RUNTIME_DIR":str(rt)}), "sem socket")
        expect_error(lambda: WRAP["prepare"]([], {"WAYLAND_DISPLAY":"wayland-0",
                    "XDG_RUNTIME_DIR":str(rt),"WAYLAND_SOCKET":""}), "herdado")
    env=dict(os.environ,HOME="/home/lab",XDG_RUNTIME_DIR="/lab-runtime",WAYLAND_SOCKET="")
    r=subprocess.run([sys.executable,str(PROOF),"start",str(os.getpid())],env=env,
                     capture_output=True,text=True)
    assert r.returncode and "no inherited Wayland FD" in r.stderr
    print("PASS offline proc/FD/parser fixtures and real file/symlink/environment negatives")


def activation_argv():
    # Exercise the exact command payload for the previous Telegram regression
    # without a live bus. The fake busctl prints argv; no IPC is simulated or
    # claimed. The real private bus activation fixture above remains separate.
    text=ACT.read_text()
    command=next(line for line in text.splitlines() if line.startswith("busctl "))
    assert 'listener=$(python3 /lab-private-wayland.py resolve "$1" "$2")' in text
    assert '[[ $listener == "$WAYLAND_DISPLAY" ]]' in text
    assert '! -v WAYLAND_SOCKET' in text
    assert '${DBUS_SESSION_BUS_ADDRESS:-} == unix:path=/lab-runtime/plasma-bus' in text
    with tempfile.TemporaryDirectory() as d:
        fake=Path(d)/"busctl"
        fake.write_text("#!/usr/bin/python3\nimport json,sys;print(json.dumps(sys.argv[1:]))\n")
        fake.chmod(0o700)
        for name in M["NAMES"]:
            env=dict(PATH=d, DBUS_SESSION_BUS_ADDRESS="unix:path=/lab-runtime/plasma-bus",
                     WAYLAND_DISPLAY=name,QT_QPA_PLATFORM="wayland",XDG_RUNTIME_DIR="/lab-runtime")
            args=json.loads(subprocess.check_output(["/usr/bin/bash","-ec",command],env=env,text=True))
            assert args==["--timeout=5","--address=unix:path=/lab-runtime/plasma-bus","call",
                          "org.freedesktop.DBus","/org/freedesktop/DBus","org.freedesktop.DBus",
                          "UpdateActivationEnvironment","a{ss}","5","WAYLAND_DISPLAY",name,
                          "QT_QPA_PLATFORM","wayland","XDG_RUNTIME_DIR","/lab-runtime",
                          "QSG_RHI_BACKEND","opengl","XDG_SESSION_TYPE","wayland"]
    print("PASS exact Telegram activation argv for both approved basenames (fixture, no D-Bus)")


def main():
    offline_cases()
    activation_argv()
    # Do not try alternative execution routes when the current sandbox denies
    # AF_UNIX. Report the missing real listener/daemon gate explicitly.
    try:
        capability=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
    except PermissionError as e:
        if e.errno not in (errno.EPERM,errno.EACCES):
            raise
        print("NOT_RUN real AF_UNIX and private D-Bus fixtures: sandbox refused socket creation")
        return
    capability.close()
    live_sockets()
    for name in M["NAMES"]:
        activated(name)


if __name__ == "__main__":
    main()
