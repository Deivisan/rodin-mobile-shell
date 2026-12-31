#!/usr/bin/env python3
"""Read only exact active NetworkManager profile object paths, never settings/SSID."""
import json
import re
import subprocess as sp
NAME='org.freedesktop.NetworkManager'; ROOT='/org/freedesktop/NetworkManager'
def get(path,interface,key):
 return json.loads(sp.check_output(['busctl','--system','--json=short','get-property',NAME,path,interface,key],text=True,timeout=3))['data']
a=get(ROOT,NAME,'ActiveConnections')
assert isinstance(a,list) and 0<len(a)<=8, 'no supported active profile scope'
for conn in a:
 assert re.fullmatch(ROOT+'/ActiveConnection/[0-9]+',conn)
 profile=get(conn,NAME+'.Connection.Active','Connection')
 if isinstance(profile,list): assert len(profile)==1;profile=profile[0]
 assert re.fullmatch(ROOT+'/Settings/[0-9]+',profile)
 print(profile)
