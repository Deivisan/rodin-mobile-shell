#!/usr/bin/python3
import socket,struct,sys,time
from pathlib import Path
p=Path(__file__).resolve().parent/"runtime-virtual-sw/rodin-plasma-nested"
s=socket.socket(socket.AF_UNIX);s.settimeout(3);s.connect(str(p))
def req(obj,op,payload=b""):s.sendall(struct.pack("<II",obj,((len(payload)+8)<<16)|op)+payload)
def exact(n):
 b=b""
 while len(b)<n:
  c=s.recv(n-len(b))
  if not c:raise EOFError
  b+=c
 return b
def msg():
 obj,h=struct.unpack("<II",exact(8));return obj,h&65535,exact((h>>16)-8)
def st(v):
 x=v.encode()+b"\x00";return struct.pack("<I",len(x))+x+b"\x00"*((-len(x))%4)
req(1,1,struct.pack("<I",2));req(1,0,struct.pack("<I",3));g=[]
while True:
 obj,op,b=msg()
 if (obj,op)==(2,0):
  n,l=struct.unpack_from("<II",b);i=b[8:8+l-1].decode();v=struct.unpack_from("<I",b,8+((l+3)&~3))[0];g.append((n,i,v))
 if (obj,op)==(3,0):break
print("globals",len(g),"input",[i for _,i,_ in g if "input" in i or "virtual" in i])
fake=[x for x in g if x[1]=="org_kde_kwin_fake_input"]
if not fake:sys.exit(2)
n,i,v=fake[0];req(2,0,struct.pack("<I",n)+st(i)+struct.pack("<II",min(v,6),4));req(4,0,st("Rodin virtual QA")+st("Dedicated synthetic touch test, no physical output"))
mode=sys.argv[1] if len(sys.argv)>1 else "drawer"
if mode=="drawer": x,y,yy=305,1220,620
elif mode=="shade": x,y,yy=300,5,750
elif mode=="home": x,y,yy=305,1340,750
elif mode=="tap-home": x,y,yy=305,1338,1338
elif mode=="tap-recent": x,y,yy=163,1338,1338
elif mode=="tap-search": x,y,yy=300,50,50
else: raise ValueError(mode)
req(4,4,struct.pack("<Iii",1,x*256,y*256));req(4,8);time.sleep(.08)
for k in range(1,12):
 req(4,5,struct.pack("<Iii",1,x*256,round(y+(yy-y)*k/11)*256));req(4,8);time.sleep(.03)
req(4,6,struct.pack("<I",1));req(4,8);req(1,0,struct.pack("<I",5))
while True:
 obj,op,b=msg()
 if obj==1 and op==0:raise RuntimeError(b)
 if (obj,op)==(5,0):break
print("protocol request accepted (visual change must be checked)",mode)
