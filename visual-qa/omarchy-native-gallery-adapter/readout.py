#!/usr/bin/python3
from pathlib import Path
import json,os,sys,platform
# Read-only once from exact named files. No probing registers or control interfaces.
out=Path(sys.argv[1])
def integer(p):
 try:return int(p.read_text().strip())
 except (OSError,ValueError):return None
def gettemp(name):
 for z in Path('/sys/class/thermal').glob('thermal_zone*'):
  try:
   if (z/'type').read_text().strip()==name:
    v=integer(z/'temp')
    return v/1000 if v is not None and 0<v<120000 else None
  except OSError: pass
 return None
battery={}
for n in ('bms','battery'):
 root=Path('/sys/class/power_supply')/n
 cap=integer(root/'capacity')
 if cap is not None and 0<=cap<=100:
  battery={'available':True,'capacity':cap,'status':'Read-only snapshot; charge state unverified','temperature_c':gettemp('battery')}
  break
if not battery:battery={'available':False,'status':'Unavailable'}
out.write_text(json.dumps({'battery':battery,'soc_temp':gettemp('soc_max'),'about':{'available':True,'source':'rodin-private-virtual','hostname':None,'os':None,'kernel':platform.release(),'model':None,'slot':None,'rodin_proven':False}})+'\n')
