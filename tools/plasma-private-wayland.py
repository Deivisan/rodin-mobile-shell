#!/usr/bin/env python3
"""Identify the real listening socket of the newly spawned private KWin."""
import argparse
import os
from pathlib import Path
import re
import stat
import sys

RUNTIME = Path("/lab-runtime")
NAMES = ("rodin-plasma-dsi", "wayland-0")


class Pending(Exception):
    """The bounded child startup loop may try again."""


def need(ok, why):
    if not ok:
        raise ValueError(why)


def server_identity(pid, proc=Path("/proc")):
    need(type(pid) is int and pid > 1, "invalid child PID")
    p = proc / str(pid)
    need(p.stat().st_uid == os.geteuid(), "child PID owner differs")
    raw = (p / "stat").read_text()
    head, sep, tail = raw.rpartition(")")
    fields = tail.split()
    need(sep and head.startswith(str(pid) + " (") and len(fields) >= 20
         and fields[19].isdigit() and fields[0] not in ("Z", "X", "x"),
         "invalid/dead child PID")
    return head[len(str(pid)) + 2:], fields[19]


def socket_stat(path):
    info = path.lstat()  # never follow a symlink
    need(stat.S_ISSOCK(info.st_mode) and info.st_uid == os.geteuid(),
         "not an owned real socket: " + path.name)
    return info


def socket_id(info):
    return info.st_dev, info.st_ino, info.st_uid, info.st_mode


def listener_name(pid, start, runtime=RUNTIME, proc=Path("/proc")):
    # Caller supplies the PID returned by its own KWin spawn, not an arbitrary
    # display string. Reconfirm its start time to reject PID reuse.
    comm, actual_start = server_identity(pid, proc)
    need(start == actual_start, "child PID start time differs")
    info = runtime.lstat()
    need(stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid()
         and stat.S_IMODE(info.st_mode) == 0o700 and runtime.resolve() == runtime,
         "runtime must be the owned private directory")
    parent = socket_stat(runtime / "parent-wayland")
    present = [name for name in NAMES if os.path.lexists(runtime / name)]
    need(len(present) <= 1, "ambiguous child sockets")
    need(not any(re.fullmatch(r"wayland-[0-9]+", p.name) and p.name not in NAMES
                 for p in runtime.iterdir()), "unexpected Wayland socket name")
    if not present:
        raise Pending()
    path = runtime / present[0]
    first = socket_stat(path)
    need(socket_id(first) != socket_id(parent), "child path is the parent socket")
    if comm != "kwin_wayland":
        raise Pending()  # shell has not exec'd KWin yet

    # /proc/net/unix is namespace-wide: the pathname alone is not ownership.
    # Require exactly one listening stream row AND its socket inode in this
    # exact server's FD table, as distinct from the connected parent socket.
    p = proc / str(pid)
    rows = [line.split(maxsplit=7) for line in (p / "net/unix").read_text().splitlines()]
    # Linux 6.6 af_unix.c: unix_stream_connect copies the listener's
    # address to its connection socket; unix_seq_show prints that address
    # even for queued/accepted/closing connections (states 02/03/04).
    # Exclude only these non-listening stream rows. A second listener or
    # separately bound/unconnected socket (state 01) remains ambiguous.
    # Rodin source: a0cfbbf00a8c, lines 1628-1662 and 3356-3394.
    matches = [r for r in rows if len(r) == 8 and r[7] == str(path)
               and not (r[3] == "00000000" and r[4] == "0001"
                        and r[5] in ("02", "03", "04"))]
    need(len(matches) <= 1, "ambiguous socket inode")
    if not matches:
        raise Pending()  # pathname creation/listen may still be in progress
    row = matches[0]
    need(row[6].isdigit() and int(row[6]) > 0, "invalid listener inode")
    fds = set()
    for fd in (p / "fd").iterdir():
        try:
            fds.add(os.readlink(fd))
        except FileNotFoundError:
            continue
    need("socket:[" + row[6] + "]" in fds, "socket not held by the child KWin")
    need(row[4] == "0001" and row[5] == "01", "not a bound stream socket")
    if not int(row[3], 16) & 0x10000:
        raise Pending()  # bind without listen is not a usable listener

    need(socket_id(socket_stat(path)) == socket_id(first)
         and socket_id(socket_stat(runtime / "parent-wayland")) == socket_id(parent)
         and [n for n in NAMES if os.path.lexists(runtime / n)] == present
         and server_identity(pid, proc) == (comm, start),
         "listener/parent/PID changed during verification")
    return present[0]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("start", "resolve"))
    p.add_argument("pid", type=int)
    p.add_argument("start", nargs="?")
    a = p.parse_args()
    try:
        need(os.environ.get("HOME") == "/home/lab"
             and os.environ.get("XDG_RUNTIME_DIR") == str(RUNTIME)
             and "WAYLAND_SOCKET" not in os.environ,
             "requires isolated child and no inherited Wayland FD")
        if a.action == "start":
            need(a.start is None, "unexpected start argument")
            print(server_identity(a.pid)[1])
        else:
            need(a.start is not None and a.start.isdigit(), "missing child start time")
            print(listener_name(a.pid, a.start))
    except Pending:
        sys.exit(3)
    except (OSError, ValueError) as ex:
        sys.exit("PRIVATE_WAYLAND_GATE_REJECTED: " + str(ex))


if __name__ == "__main__":
    main()
