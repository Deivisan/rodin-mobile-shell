#!/usr/bin/python3
import os,dbus,time,sys,json,tempfile
from pathlib import Path
from PIL import Image
base=Path(__file__).resolve().parent; rt=base/"runtime-virtual-sw"; bus=dbus.bus.BusConnection(f"unix:path={rt/'plasma-bus'}")
d=dbus.Interface(bus.get_object("org.freedesktop.DBus","/org/freedesktop/DBus"),"org.freedesktop.DBus")
print("services", [str(n) for n in d.ListNames() if "kde" in str(n)])
p=base/"virtual-output.png"
fd,tmp=tempfile.mkstemp(dir=base,prefix="capture-")
try:
    iface=dbus.Interface(bus.get_object("org.kde.KWin.ScreenShot2","/org/kde/KWin/ScreenShot2"),"org.kde.KWin.ScreenShot2")
    meta=iface.CaptureScreen("Virtual-0",dbus.Dictionary({},signature="sv"),dbus.types.UnixFd(fd),timeout=10)
    meta={str(k):(str(v) if not isinstance(v,(int,float)) else int(v) if isinstance(v,int) else float(v)) for k,v in meta.items()}
    print("meta",meta)
    width,height,stride,fmt=map(int,[meta["width"],meta["height"],meta["stride"],meta["format"]])
    for _ in range(30):
        if os.fstat(fd).st_size>=stride*height:break
        time.sleep(.1)
    os.lseek(fd,0,os.SEEK_SET); data=os.read(fd,stride*height)
    if len(data)!=stride*height:raise RuntimeError("incomplete screenshot")
    raw={4:"BGRX",5:"BGRA",6:"BGRA",16:"RGBX",17:"RGBA",18:"RGBA"}.get(fmt)
    if not raw:raise RuntimeError(f"unsupported QImage format {fmt}")
    mode="RGB" if raw in ("BGRX","RGBX") else "RGBA"
    im=Image.frombytes(mode,(width,height),data,"raw",raw,stride,1).convert("RGB"); im.save(p)
    print("colors",len(im.getcolors(maxcolors=width*height)),p)
    (base/"capture-meta.json").write_text(json.dumps(meta,indent=2)+"\n")
finally:
    os.close(fd); Path(tmp).unlink(missing_ok=True)
