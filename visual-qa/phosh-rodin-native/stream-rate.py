#!/usr/bin/env python3
"""Stream one already-verified local tar at a bounded average byte rate."""
import argparse,os,sys,time
parser=argparse.ArgumentParser()
parser.add_argument("tar")
parser.add_argument("--mib-s",type=float,default=5.0)
args=parser.parse_args()
if not (0.5 <= args.mib_s <= 5.0):
    parser.error("transfer rate outside the planned range [0.5, 5] MiB/s")
rate=args.mib_s*1024*1024
start=time.monotonic()
size=0
try:
    with open(args.tar, "rb") as f:
        for chunk in iter(lambda:f.read(128*1024),b""):
            size+=len(chunk)
            wait=start+size/rate-time.monotonic()
            if wait>0:time.sleep(wait)
            sys.stdout.buffer.write(chunk)
            sys.stdout.buffer.flush()
except BrokenPipeError:
    os.dup2(os.open(os.devnull,os.O_WRONLY),sys.stdout.fileno())
    raise SystemExit(1)
