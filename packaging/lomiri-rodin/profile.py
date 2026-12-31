#!/usr/bin/env python3
"""Stage a private Lomiri DeviceInfo profile; never activate or alter the current session."""
import argparse
import hashlib
import json
from pathlib import Path
import re

PIN = "4d7533226026ce39920d0e8d9b225347a771b4ba"


def validate(panel, observation):
    if (panel.get("schema"), panel.get("board"), panel.get("coordinate_system"),
        panel.get("panel_native_px"), panel.get("cutout_envelope_xyxy_px")) != (
            "rodin-panel-geometry/v1", "xiaomi,rodin", "portrait-native-top-left-half-open",
            [1220, 2712], [571, 0, 649, 102]):
        raise ValueError("panel contract mismatch")
    # This is an operator-supplied observation, not a live hardware attestation.
    # 0.6.2 treats screenIndex == 0 as internal. Never install the profile in
    # a session whose single primary cannot be confirmed as DSI.
    if observation.get("scope") != "lomiri-private" or observation.get("board") != panel["board"]:
        raise ValueError("wrong profile scope or device")
    outputs = observation.get("outputs")
    if not isinstance(outputs, list) or len(outputs) != 1 or not isinstance(outputs[0], dict):
        raise ValueError("single output required")
    out = outputs[0]
    if (not re.fullmatch(r"DSI-[0-9]+", str(out.get("name"))) or
        out.get("index") != 0 or out.get("primary") is not True or
        out.get("mode_px") != panel["panel_native_px"] or
        out.get("qml_size") != panel["panel_native_px"] or
        out.get("qml_dpr") != 1 or out.get("orientation") != "portrait"):
        raise ValueError("primary internal DSI/native portrait coordinates required")


def device_yaml(panel, observation):
    validate(panel, observation)
    l, t, r, b = panel["cutout_envelope_xyxy_px"]
    rect = f"{l} {t} {r-l} {b-t}"
    # Qt coordinate system stays at native size; 25 px is a candidate GU from
    # 1220px/390.4dp * 8dp. 3gu is shorter than the envelope, hence explicit height.
    return f"""rodin:
  Name: rodin
  PrettyName: POCO X7 Pro
  DeviceType: phone
  PrimaryOrientation: Portrait
  SupportedOrientations:
    - Portrait
  GridUnit: 25
  CollapsedPanelHeight: {b}
  DisplayCutoutsCollapsed:
    - {rect}
  DisplayCutoutsCollapsedLight:
    - {rect}
  DisplayCutoutsExpanded:
    - {rect}
"""


def stage(panel_file, observation_file, dest):
    panel_bytes = panel_file.read_bytes()
    obs = json.loads(observation_file.read_bytes())
    yaml = device_yaml(json.loads(panel_bytes), obs)
    dest = dest.resolve()
    if dest == Path("/") or not dest.is_dir() or any(dest.iterdir()):
        raise ValueError("destination must be an existing empty private directory")
    devices = dest / "devices"
    devices.mkdir()
    (devices / "rodin.yaml").write_text(yaml)
    # No generic distribution features, radio, power or recovery declarations.
    (dest / "default.yaml").write_text("defaults:\n  default:\n    Name: generic\n    DeviceType: desktop\n")
    env = {
        "DEVICEINFO_CONFIG_PATH": str(dest),
        "DEVICEINFO_DEVICE_PATH": str(devices),
        "DEVICEINFO_DEVICE_NAME": "rodin",
        "GRID_UNIT_PX": "25",
    }
    (dest / "profile-env.json").write_text(json.dumps(env, indent=2) + "\n")
    (dest / "receipt.json").write_text(json.dumps({
        "profile": "lomiri-rodin-inactive", "contract": PIN,
        "panel_sha256": hashlib.sha256(panel_bytes).hexdigest(),
        "device_yaml_sha256": hashlib.sha256(yaml.encode()).hexdigest(),
        "status": "PROFILE_STAGED_ONLY", "physical_identity_verified_by_tool": False,
        "shell_runtime": "NOT_TESTED",
    }, indent=2) + "\n")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("panel", type=Path, help="canonical panel-profile.json")
    p.add_argument("observation", type=Path, help="private session output layout observation")
    p.add_argument("dest", type=Path, help="existing empty staging directory")
    a = p.parse_args()
    try:
        stage(a.panel, a.observation, a.dest)
    except (ValueError, OSError) as e:
        p.exit(2, f"profile refused: {e}\n")


if __name__ == "__main__":
    main()
