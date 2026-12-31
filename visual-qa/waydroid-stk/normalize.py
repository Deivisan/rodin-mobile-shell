#!/usr/bin/env python3
"""Normalize STK app frame times OR SurfaceFlinger present times. No device I/O."""
import argparse
import csv
import json
import math
from pathlib import Path
import re


def nonblank(rows):
    return [r for r in rows if any(cell.strip() for cell in r)]


def stk_profile(profile, report):
    with profile.open(newline="", encoding="utf-8") as f:
        rows = nonblank(csv.reader(f))
    if not rows or rows[0][0].strip() != '# "Main loop(1)"':
        raise ValueError("missing STK 1.5 Main loop first marker")
    times_us = []
    for r in rows[1:]:
        if not re.fullmatch(r"\d+", r[0].strip()):
            raise ValueError("non-integer/negative frame timing")
        value = int(r[0])
        if value:
            times_us.append(value)
        elif times_us:
            raise ValueError("zero after positive frame; incomplete profiler")
    if len(times_us) < 2:
        raise ValueError("too few profiled frames")

    with report.open(newline="", encoding="utf-8") as f:
        rep = nonblank(csv.reader(f))
    if (len(rep) < 6 or len(rep[0]) < 2 or rep[0][0].strip() != "Total frame count"
            or rep[0][1].strip() != "Total profiling time (ms)"):
        raise ValueError("wrong perf-report format")
    if int(rep[1][0]) != len(times_us) or int(rep[1][1]) != sum(times_us) // 1000:
        raise ValueError("profile duration/count disagree with aggregate")
    if rep[4][0].strip() != "Graphics parameters" or rep[5][0].strip() != "Values":
        raise ValueError("graphics metadata missing")
    keys = [k.strip() for k in rep[4][1:] if k.strip()]
    vals = [v.strip() for v in rep[5][1:] if v.strip()]
    if not keys or len(keys) != len(vals) or len(set(keys)) != len(keys):
        raise ValueError("malformed graphics metadata")
    graphics = dict(zip(keys, vals))
    for k in ("Resolution width", "Resolution height", "Render resolution"):
        if k not in graphics or not math.isfinite(float(graphics[k])) or float(graphics[k]) <= 0:
            raise ValueError("invalid/missing resolution")
    return [u / 1000 for u in times_us], {"source": "stk_main_loop_cpu0", "graphics": graphics}


MAX = 2**63 - 1


def parse_latency(path):
    rows = path.read_text(encoding="utf-8").splitlines()
    if not rows or not rows[0].strip().isdigit() or int(rows[0]) <= 0:
        raise ValueError("missing SurfaceFlinger period")
    timestamps = set()
    for r in rows[1:]:
        vals = r.split()
        if len(vals) != 3 or not all(re.fullmatch(r"\d+", v) for v in vals):
            raise ValueError("bad/unsupported SurfaceFlinger latency table")
        t = int(vals[1])  # actualPresentTime, NOT desiredPresentTime/frameReadyTime
        if 0 < t < MAX:
            timestamps.add(t)
    if len(timestamps) < 2:
        raise ValueError("insufficient valid present fences (not supported or no frames)")
    return int(rows[0]), timestamps


def sf_series(paths, start_ns, end_ns):
    if len(paths) < 2 or not 0 < start_ns < end_ns:
        raise ValueError("need >=2 polls and explicit same-clock replay bounds")
    seen = set()
    prev = None
    period = None
    for p in paths:
        now_period, batch = parse_latency(p)
        if period is not None and period != now_period:
            raise ValueError("refresh changed; compare separately")
        if prev is not None and (not prev.intersection(batch) or max(batch) < max(prev)):
            raise ValueError("unverifiable ring overlap/order (possible missed frames/reset)")
        seen.update(batch)
        prev = batch
        period = now_period
    ordered = sorted(seen)
    if ordered[0] > start_ns or ordered[-1] < end_ns:
        raise ValueError("bounds not covered by successful presents")
    in_window = [x for x in ordered if start_ns <= x <= end_ns]
    if len(in_window) < 2:
        raise ValueError("too few presents within replay bounds")
    return [(b - a) / 1e6 for a, b in zip(in_window, in_window[1:])], {
        "source": "sf_guest_layer_actual_present", "refresh_period_ns": period,
        "start_ns": start_ns, "end_ns": end_ns,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--csv", required=True, type=Path)
    p.add_argument("--metadata", required=True, type=Path)
    sub = p.add_subparsers(dest="mode", required=True)
    a = sub.add_parser("stk-profile")
    a.add_argument("profile", type=Path)
    a.add_argument("report", type=Path)
    b = sub.add_parser("sf-present")
    b.add_argument("--start-ns", required=True, type=int)
    b.add_argument("--end-ns", required=True, type=int)
    b.add_argument("snapshots", type=Path, nargs="+")
    args = p.parse_args()
    if args.csv.resolve() == args.metadata.resolve():
        p.error("csv and metadata must be distinct")
    if args.csv.exists() or args.metadata.exists():
        p.error("output exists; choose a fresh evidence directory")
    try:
        timings, meta = (stk_profile(args.profile, args.report) if args.mode == "stk-profile"
                         else sf_series(args.snapshots, args.start_ns, args.end_ns))
    except (OSError, ValueError, IndexError, csv.Error) as e:
        p.error(str(e))
    with args.csv.open("x", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["frame_ms"])
        w.writerows([[format(v, ".6f")] for v in timings])
    with args.metadata.open("x", encoding="utf-8") as f:
        json.dump({**meta, "samples": len(timings), "claim": "timing_derived_not_device_validation"}, f,
                  indent=2, sort_keys=True)
        f.write("\n")


if __name__ == "__main__":
    main()
