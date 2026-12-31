#!/usr/bin/python3
"""Capture only the dedicated Omarchy session's Virtual-0; no host/live desktop bus."""
import ctypes as C, os, re, struct, sys, time, tempfile, zlib, json
from pathlib import Path
gio=C.CDLL("libgio-2.0.so.0")
glib=C.CDLL("libglib-2.0.so.0")
P=C.c_void_p; S=C.c_char_p; I=C.c_int; PP=C.POINTER(P)
class GError(C.Structure):
    _fields_=[("domain",C.c_uint32),("code",I),("message",S)]
def signature(lib,name,args,result):
    f=getattr(lib,name); f.argtypes=args; f.restype=result; return f
new=signature(gio,"g_dbus_connection_new_for_address_sync",[S,I,P,P,PP],P)
fd_new=signature(gio,"g_unix_fd_list_new",[],P)
fd_append=signature(gio,"g_unix_fd_list_append",[P,I,PP],I)
call=signature(gio,"g_dbus_connection_call_with_unix_fd_list_sync",[P,S,S,S,S,P,P,I,I,P,PP,P,PP],P)
vtype=signature(glib,"g_variant_type_new",[S],P)
parse=signature(glib,"g_variant_parse",[P,S,P,P,PP],P)
vprint=signature(glib,"g_variant_print",[P,I],S)
def checked(val,error):
    if not val:
        msg=C.cast(error,C.POINTER(GError)).contents.message.decode() if error.value else "unknown error"
        raise RuntimeError(msg)
    return val
def params():
    err=P(); return checked(parse(vtype(b"(sa{sv}h)"),b"('Virtual-0', {}, 0)",None,None,C.byref(err)),err)
def png(width,height,stride,fmt,data):
    if len(data)!=stride*height:raise RuntimeError("incomplete frame")
    if fmt not in (4,5,6,16,17,18):raise RuntimeError(f"unhandled QImage format {fmt}")
    rows=[]
    for y in range(height):
        row=data[y*stride:y*stride+width*4]; rgb=bytearray(width*3)
        if fmt in (4,5,6):rgb[0::3]=row[2::4];rgb[1::3]=row[1::4];rgb[2::3]=row[0::4]
        else:rgb[0::3]=row[0::4];rgb[1::3]=row[1::4];rgb[2::3]=row[2::4]
        rows.append(b"\0"+bytes(rgb))
    def chunk(tag,payload):
        return struct.pack(">I",len(payload))+tag+payload+struct.pack(">I",zlib.crc32(tag+payload)&0xffffffff)
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",width,height,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(b"".join(rows),3))+chunk(b"IEND",b"")
if sys.argv[1:]==["--self-test"]:
    print(vprint(params(),1).decode());assert png(1,1,4,16,b"\x17\x93\xd1\xff").startswith(b"\x89PNG")
    sys.exit(0)
if len(sys.argv)!=3:raise SystemExit("usage: capture-native.py <private-runtime> <name.png>")
runtime=Path(sys.argv[1]).resolve(); output=runtime/sys.argv[2]
if output.parent!=runtime or output.suffix!=".png":raise SystemExit("output confined to private runtime")
assert (runtime/"rodin-omarchy-qml").is_socket() and (runtime/"omarchy-bus").is_socket(), "native private session unavailable"
rtfd=os.open(runtime,os.O_RDONLY|os.O_DIRECTORY)
err=P(); conn=checked(new(f"unix:path=/proc/self/fd/{rtfd}/omarchy-bus".encode(),9,None,None,C.byref(err)),err)
with tempfile.TemporaryFile(dir=runtime) as f:
    fds=fd_new(); err=P(); index=fd_append(fds,f.fileno(),C.byref(err)); assert index==0
    err=P(); reply=checked(call(conn,b"org.kde.KWin.ScreenShot2",b"/org/kde/KWin/ScreenShot2",b"org.kde.KWin.ScreenShot2",b"CaptureScreen",params(),None,0,12000,fds,None,None,C.byref(err)),err)
    result=vprint(reply,1).decode()
    print(result)
    fields={n:int(re.search(r"'"+n+r"': <(?:uint32 )?(\d+)>",result).group(1)) for n in ("format","width","height","stride")}
    width,height,stride,fmt=(fields[n] for n in ("width","height","stride","format"))
    assert 0<width<=1220 and 0<height<=2712 and width*4<=stride<=width*4+128
    for _ in range(60):
        if os.fstat(f.fileno()).st_size>=stride*height:break
        time.sleep(.1)
    f.seek(0);data=f.read(stride*height)
    with output.open("xb") as out:out.write(png(width,height,stride,fmt,data))
    (output.with_suffix(".json")).write_text(json.dumps(fields,indent=2)+"\n")
    print("native virtual screenshot",output.name,width,height)
