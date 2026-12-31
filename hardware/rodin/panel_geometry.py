"""Project a Rodin cutout envelope into an observed full-panel Wayland viewport.

Pure arithmetic; does not open the display, select a connector or request modes.
The caller establishes board identity, output provenance and unmirrored orientation.
"""
import argparse
import json
from pathlib import Path

PROFILE = Path(__file__).with_name("panel-profile.json")
PHYSICAL = {"internal", "internal-nested-fullscreen"}
OTHER = {"virtual", "external", "nested-window"}


def project(profile, *, board, output, panel, logical, clockwise):
    if output in OTHER:
        return {"state": "not_applicable", "rect_logical": None}
    if output not in PHYSICAL or board != profile["board"]:
        return {"state": "unknown", "rect_logical": None}
    if (type(clockwise) is not int or clockwise not in (0, 90, 180, 270)
            or len(panel) != 2 or len(logical) != 2
            or any(type(v) is not int or not 0 < v <= 32768
                   for v in [*panel, *logical])
            or list(panel) != profile["panel_native_px"]):
        return {"state": "unknown", "rect_logical": None}
    w, h = panel
    lw, lh = logical
    a, b, c, d = profile["cutout_envelope_xyxy_px"]
    if not (0 <= a < c <= w and 0 <= b < d <= h):
        raise ValueError("invalid board profile bounds")
    boxes = {
        0: (w, h, a, b, c, d),
        90: (h, w, h-d, a, h-b, c),
        180: (w, h, w-c, h-d, w-a, h-b),
        270: (h, w, b, w-c, d, w-a),
    }
    rw, rh, x1, y1, x2, y2 = boxes[clockwise]
    # One common scale, allowing rounding of the reported logical width/height.
    if abs(lw * rh - lh * rw) > rw + rh:
        return {"state": "unknown", "rect_logical": None}
    return {"state": "projected", "rect_logical": [
        x1*lw//rw, y1*lh//rh, (x2*lw+rw-1)//rw, (y2*lh+rh-1)//rh]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--board", required=True)
    p.add_argument("--output", required=True, choices=sorted(PHYSICAL | OTHER | {"unknown"}))
    p.add_argument("--panel", type=int, nargs=2, required=True,
                   help="unrotated internal panel dimensions in physical pixels")
    p.add_argument("--logical", type=int, nargs=2, required=True,
                   help="actual full output logical width and height")
    p.add_argument("--clockwise", type=int, required=True,
                   help="rotation from native portrait to the shell coordinate system")
    args = p.parse_args()
    print(json.dumps(project(json.loads(PROFILE.read_text()), **vars(args))))


if __name__ == "__main__":
    main()
