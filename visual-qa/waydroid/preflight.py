#!/usr/bin/env python3
"""Waydroid evidence only: read a Kconfig or inspect the local running host."""

import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import stat
import sys


PATTERN = re.compile(r"(CONFIG_[A-Z0-9_]+)=(.*)|# (CONFIG_[A-Z0-9_]+) is not set")
KCONFIG = {
    "lxc_namespaces": (
        "CONFIG_NAMESPACES", "CONFIG_UTS_NS", "CONFIG_IPC_NS", "CONFIG_PID_NS",
        "CONFIG_NET_NS", "CONFIG_USER_NS",
    ),
    "cgroups_and_seccomp": (
        "CONFIG_CGROUPS", "CONFIG_CGROUP_BPF", "CONFIG_BPF_SYSCALL",
        "CONFIG_SECCOMP", "CONFIG_SECCOMP_FILTER",
    ),
    "image_mount_primitives": ("CONFIG_BLK_DEV_LOOP", "CONFIG_EXT4_FS", "CONFIG_OVERLAY_FS"),
    "network_primitives": ("CONFIG_VETH", "CONFIG_BRIDGE", "CONFIG_NF_NAT"),
}
BINDER_ROLES = {
    "binder": ("anbox-binder", "puddlejumper", "bonder", "binder"),
    "hwbinder": ("anbox-hwbinder", "hwpuddlejumper", "hwbonder", "hwbinder"),
    "vndbinder": ("anbox-vndbinder", "vndpuddlejumper", "vndbonder", "vndbinder"),
}


def parse_config(data):
    result = {}
    for line in data.decode("utf-8").splitlines():
        if m := PATTERN.fullmatch(line):
            symbol, value, disabled = m.groups()
            key = symbol or disabled
            if key in result:
                raise ValueError(f"duplicate Kconfig symbol: {key}")
            result[key] = value if symbol else "n"
    if not result:
        raise ValueError("empty or invalid Kconfig")
    return result


def summary_status(values, *, any_enabled=False):
    supported = tuple(value in ("y", "m") for value in values)
    if any_enabled:
        if any(supported):
            return "CONFIG_OK"
        return "UNKNOWN" if None in values else "CONFIG_MISSING"
    if all(supported):
        return "CONFIG_OK"
    if any(value is not None and value not in ("y", "m") for value in values):
        return "CONFIG_MISSING"
    return "UNKNOWN"


def inspect_config(config):
    def row(names, *, any_enabled=False):
        values = {name: config.get(name) for name in names}
        return {"status": summary_status(tuple(values.values()), any_enabled=any_enabled),
                "values": values}

    groups = {key: row(names) for key, names in KCONFIG.items()}
    groups["binder_driver"] = row(("CONFIG_ANDROID_BINDER_IPC", "CONFIG_ANDROID_BINDER_IPC_RUST"),
                                  any_enabled=True)
    groups["binderfs"] = row(("CONFIG_ANDROID_BINDERFS",))
    groups["shared_memory"] = row(("CONFIG_MEMFD_CREATE", "CONFIG_ASHMEM"), any_enabled=True)
    return {
        "groups": groups,
        "extra": {key: config.get(key) for key in (
            "CONFIG_ANDROID_BINDER_DEVICES", "CONFIG_COMPAT", "CONFIG_PSI",
            "CONFIG_PSI_DEFAULT_DISABLED", "CONFIG_NF_TABLES", "CONFIG_IP_NF_IPTABLES",
            "CONFIG_IP_NF_NAT", "CONFIG_SECURITY_APPARMOR", "CONFIG_SECURITY_SELINUX",
        )},
    }


def char_device(path):
    # Only stat the node: no open, ioctl, bind, chmod, or read of any device.
    try:
        return stat.S_ISCHR(path.stat().st_mode)
    except OSError:
        return False


def maybe_text(path):
    try:
        return path.read_text()
    except OSError:
        return None


def inspect_runtime():
    filesystem_text = maybe_text(Path("/proc/filesystems"))
    filesystems = set(line.split()[-1] for line in filesystem_text.splitlines()
                      if line.split()) if filesystem_text is not None else None
    runtime_dir, display = (os.environ.get(k) for k in ("XDG_RUNTIME_DIR", "WAYLAND_DISPLAY"))
    wayland = None
    if runtime_dir and display:
        try:
            st = (Path(runtime_dir) / display).stat()
            wayland = stat.S_ISSOCK(st.st_mode) and st.st_uid == os.geteuid()
        except OSError:
            wayland = False
    devices = Path("/dev")
    return {
        "arch": platform.machine(),
        "release": platform.release(),
        "binderfs_registered": ("binder" in filesystems) if filesystems is not None else None,
        "binderfs_control_node": char_device(devices / "binderfs/binder-control"),
        "binder_top_level_roles": {
            role: any(char_device(devices / candidate) for candidate in candidates)
            for role, candidates in BINDER_ROLES.items()
        },
        "ashmem_node": char_device(devices / "ashmem"),
        "lxc_cli_in_path": all(shutil.which(name) is not None for name in ("lxc-info", "lxc-start")),
        "cgroup2_controllers_readable": maybe_text(Path("/sys/fs/cgroup/cgroup.controllers")) is not None,
        "dri_render_nodes": sum(char_device(node) for node in (devices / "dri").glob("renderD*")),
        "mali0_node": char_device(devices / "mali0"),
        "wayland_socket_for_current_user": wayland,
        "android_container_boot": "NOT_TESTED",
        "graphics_acceleration": "NOT_TESTED",
    }


def run(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--config", type=Path, help="offline raw Kconfig")
    src.add_argument("--running", action="store_true", help="read-only local host inventory")
    parser.add_argument("--expect-config-sha256", metavar="HEX")
    args = parser.parse_args(argv)
    want = args.expect_config_sha256
    if want and not re.fullmatch(r"[a-fA-F0-9]{64}", want):
        parser.error("--expect-config-sha256 needs 64 hex digits")
    report = {"scope": "RUNNING_HOST_READ_ONLY" if args.running else "OFFLINE_CONFIG",
              "waydroid_ready": "NOT_TESTED", "config": None, "runtime": None}
    try:
        data = gzip.decompress(Path("/proc/config.gz").read_bytes()) if args.running else args.config.read_bytes()
    except (OSError, EOFError) as exc:
        data = None
        if not args.running or want:
            parser.exit(2, f"config unavailable: {type(exc).__name__}\n")
    if data is not None:
        digest = hashlib.sha256(data).hexdigest()
        if want and digest != want.lower():
            parser.exit(2, "Kconfig SHA-256 mismatch\n")
        try:
            report["config"] = {"sha256": digest, "identity": "MATCH" if want else "UNPINNED",
                                **inspect_config(parse_config(data))}
        except (UnicodeError, ValueError) as exc:
            parser.exit(2, f"Kconfig rejected: {exc}\n")
    if args.running:
        report["runtime"] = inspect_runtime()
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(run())
