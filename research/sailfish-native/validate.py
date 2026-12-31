#!/usr/bin/env python3
"""Offline pinned RPM metadata verification. This script never installs or downloads."""
import argparse
import gzip
import hashlib
import json
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

C = {"c": "http://linux.duke.edu/metadata/common", "r": "http://linux.duke.edu/metadata/rpm"}
R = "{http://linux.duke.edu/metadata/repo}"
MANIFEST = Path(__file__).with_name("manifest.json")

def sha(data):
    return hashlib.sha256(data).hexdigest()

def checked(path, expected):
    data = path.read_bytes()
    if sha(data) != expected:
        raise ValueError(f"{path.name}: SHA256 mismatch")
    return data

def package(p, repo):
    loc = p.find("c:location", C).attrib["href"]
    lic = p.findtext("c:format/r:license", namespaces=C)
    ck = p.find("c:checksum", C)
    if not lic:
        raise ValueError("missing license")
    dis = ("blocked_proprietary" if "Proprietary" in lic or loc.startswith("non-oss/")
           else "blocked_unsigned_native" if repo == "native" else "review_foss_candidate")
    return dict(name=p.findtext("c:name", namespaces=C),
        arch=p.findtext("c:arch", namespaces=C), version=p.find("c:version", C).attrib,
        license=lic, location=loc, checksum={"type": ck.attrib["type"], "value": ck.text},
        requires_count=len(p.findall("c:format/r:requires/r:entry", C)), disposition=dis)

def verify_signature(directory, cfg):
    with tempfile.TemporaryDirectory() as temp:
        key = directory/"core.xml.key"
        listing = subprocess.check_output(["gpg", "--batch", "--homedir", temp, "--show-keys",
                                           "--with-colons", str(key)], text=True)
        primaries = []
        types = []
        for l in listing.splitlines():
            fields = l.split(":")
            if fields[0] in ("pub","sub"):
                types.append(fields[0])
            if fields[0] == "fpr" and types and types[-1] == "pub":
                primaries.append(fields[9])
        if primaries != [cfg["key_fingerprint"]]:
            raise ValueError("unexpected Jolla signing key")
        kr = Path(temp)/"core.gpg"
        subprocess.run(["gpg", "--batch", "--homedir", temp, "--dearmor",
                        "--output", str(kr), str(key)], check=True)
        subprocess.run(["gpgv", "--keyring", str(kr), str(directory/"core.xml.asc"),
                        str(directory/"core.xml")], check=True)

def check_repo(directory, k, cfg):
    md = checked(directory/f"{k}.xml", cfg["repomd_sha256"])
    pm = ET.fromstring(md).find(f"{R}data[@type='primary']")
    if pm.find(R+"location").attrib["href"] != cfg["primary_location"] or        pm.findtext(R+"checksum") != cfg["primary_sha256"]:
        raise ValueError(f"{k}: primary metadata pin mismatch")
    data = checked(directory/f"{k}-primary.gz", cfg["primary_sha256"])
    root = ET.fromstring(gzip.decompress(data))
    if len(root) != cfg["packages_count"]:
        raise ValueError(f"{k}: catalog count mismatch")
    target = {p["name"]:p for p in cfg["packages"]}
    actual = [package(p,k) for p in root if p.findtext("c:name",namespaces=C) in target]
    if any(p["arch"] not in ("aarch64","noarch") for p in actual):
        raise ValueError("wrong target architecture")
    if sorted(actual,key=lambda p:p["name"]) != cfg["packages"]:
        raise ValueError(f"{k}: package metadata mismatch")
    return actual

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("directory", type=Path, help="directory with pinned repomd + primary XML gzip, and Jolla key/signature")
    args=ap.parse_args()
    data=json.loads(MANIFEST.read_text())
    try:
        results={k:check_repo(args.directory,k,cfg) for k,cfg in data["repos"].items()}
        verify_signature(args.directory,data["repos"]["core"])
    except (ValueError, OSError, ET.ParseError, subprocess.CalledProcessError) as exc:
        ap.exit(1, f"BLOCKED: {exc}\n")
    for k, pkgs in results.items():
        print(f"{k}: verified pinned metadata, {len(pkgs)} selected entries")
        for p in pkgs:
            print(f"  {p['disposition']:<25} {p['name']}")
    print("BLOCKED_FULL_UI: proprietary home/Settings/Silica, no verified dependency closure or Rodin rootfs.")
    print("BLOCKED_NATIVE_PACKAGE_INSTALL: unsigned native-common index; stock Mesa not eligible for physical Rodin.")
    print("No RPM was downloaded or installed; candidate status is NOT a redistribution grant.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
