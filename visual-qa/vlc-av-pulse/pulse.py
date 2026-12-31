#!/usr/bin/env python3
"""Build or inspect a synthetic 4s A/V alignment clip; no display or audio device."""
import argparse, array, hashlib, json, math, os, subprocess, sys, tempfile
from pathlib import Path

RATE=48000
FPS=30
LENGTH=4
MARKERS=(1,2,3)
def run(args):
    return subprocess.check_output(args,stderr=subprocess.PIPE,timeout=25)
def build(m):
    # One low-amplitude diagnostic tone; smooth onset/offset, no audio playback.
    envelopes="+".join(f"pow(sin(PI*clip((t-{j})/0.100\\,0\\,1))\\,2)" for j in MARKERS)
    tones=f"aevalsrc=0.020*sin(2*PI*800*t)*({envelopes}):s={RATE}:d={LENGTH}"
    gate="+".join(f"gte(n\\,{j*FPS})*lt(n\\,{j*FPS+3})" for j in MARKERS)
    paint=f"drawbox=x=240:y=136:w=160:h=88:color=0x58a9c9:t=fill:enable={gate}"
    run(["ffmpeg","-nostdin","-v","error","-n","-f","lavfi","-i",
         "color=c=0x20252a:s=640x360:r=30:d=4","-f","lavfi","-i",tones,"-vf",paint,
         "-pix_fmt","yuv420p","-c:v","libx264","-profile:v","baseline","-preset","fast",
         "-threads","1","-crf","20","-c:a","aac","-profile:a","aac_low","-ac","1",
         "-ar","48000","-b:a","64k","-map_metadata","-1","-movflags","+faststart","-f","mp4",m])

def windows(seq):
    out=[]; start=None
    for n,active in enumerate(seq):
        if active and start is None:start=n
        if not active and start is not None:out.append((start,n));start=None
    if start is not None:out.append((start,len(seq)))
    return out

def check_samples(vid, pcm):
    if not (len(vid)==120 and 4*RATE-1<=len(pcm)<=4*RATE+1024):
        raise ValueError("unexpected decoded duration")
    # Decode the center 8x8 and downscale to one luminance value per frame.
    visual=windows(v>=85 for v in vid)
    expected=[(t*FPS,t*FPS+3) for t in MARKERS]
    if visual!=expected:raise ValueError("video did not contain the three reference pulses")
    peak=max(abs(x) for x in pcm)
    if not 160<=peak<=2000:raise ValueError("audio muted, too quiet or too loud")
    # 5ms RMS windows avoid false transitions at the tone's zero crossings.
    block=RATE//200
    rms=[math.sqrt(sum(v*v for v in pcm[n:n+block])/block) for n in range(0,len(pcm)-block+1,block)]
    sound=windows(v>65 for v in rms)
    if len(sound)!=3:raise ValueError("audio did not contain three distinct pulses")
    delta=[]
    for (vf,_),(a,b) in zip(visual,sound):
        dt=1000*(a/200-vf/FPS)
        if abs(dt)>1000/FPS or not 0.045<=(b-a)/200<=0.12:
            raise ValueError("audio pulse not aligned to the video marker")
        delta.append(round(dt,1))
    return dict(frames=len(vid),visual_onset_frames=[p[0] for p in visual],
                audio_onset_ms=[5*p[0] for p in sound],offset_ms=delta,
                peak_dbfs=round(20*math.log10(peak/32768),1))

def inspect(m):
    if not m.is_file() or not 0<m.stat().st_size<=2*1024*1024:
        raise ValueError("expect a local fixture under 2 MiB")
    streams=json.loads(run(["ffprobe","-v","error","-show_entries",
                            "stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels,start_time",
                            "-of","json",m]))["streams"]
    if len(streams)!=2:raise ValueError("expect exactly video and audio")
    v=next((x for x in streams if x["codec_type"]=="video"),{})
    a=next((x for x in streams if x["codec_type"]=="audio"),{})
    if not (v.get("codec_name")=="h264" and v.get("width")==640 and v.get("height")==360
            and v.get("r_frame_rate")=="30/1" and a.get("codec_name")=="aac"
            and a.get("sample_rate")=="48000" and a.get("channels")==1):
        raise ValueError("unexpected stream configuration")
    # Independent raw streams lose their container offset. Check the container
    # presentation origin as well rather than silently re-zeroing a delayed track.
    if not all(abs(float(x.get("start_time","inf")))<=0.001 for x in (a,v)):
        raise ValueError("unexpected presentation origin")
    prefix=["ffmpeg","-nostdin","-v","error","-threads","1","-i",m,"-t","4.1"]
    vid=run([*prefix,"-map","0:v:0","-an","-vf","crop=8:8:302:174,scale=1:1",
             "-pix_fmt","gray","-threads","1","-f","rawvideo","pipe:1"])
    pcm=array.array("h")
    pcm.frombytes(run([*prefix,"-map","0:a:0","-vn","-c:a","pcm_s16le","-f","s16le","pipe:1"]))
    if sys.byteorder!="little":pcm.byteswap()
    return {**check_samples(vid,pcm),"sha256":hashlib.sha256(m.read_bytes()).hexdigest(),
            "scope":"host software decode; no VLC, audio sink, DSI or acoustic measurement"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","inspect"));p.add_argument("media",type=Path)
    a=p.parse_args()
    if a.action=="inspect":result=inspect(a.media)
    else:
        target=a.media.absolute()
        if target.exists() or target.is_symlink():raise ValueError("output already exists")
        with tempfile.TemporaryDirectory(dir=target.parent) as temp:
            staged=Path(temp)/"pulse.mp4";build(staged);result=inspect(staged)
            os.link(staged,target)  # no overwrite if someone else created target
    print(json.dumps(result,sort_keys=True))
if __name__=="__main__":
    try:main()
    except (OSError,ValueError,subprocess.SubprocessError) as e:
        if isinstance(e,subprocess.CalledProcessError):print(e.stderr.decode(errors="replace")[:1500],file=sys.stderr)
        sys.exit(str(e))
