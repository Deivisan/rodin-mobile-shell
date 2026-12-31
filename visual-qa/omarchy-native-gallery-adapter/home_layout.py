import json
from pathlib import Path
root=Path.home()/'.config/omarchy-mobile';root.mkdir(parents=True,exist_ok=True)
items=[{'uid':'clock','type':'widget','widget':'clock','col':0,'row':0,'w':4,'h':2}]
appdir=Path('/usr/share/applications')
apps=[]
for choices in [('org.kde.dolphin','dolphin'),('org.kde.konsole','konsole'),('org.kde.kalk','kalk'),('foot','org.codeberg.dnkl.foot'),('org.kde.kwrite','org.kde.kate'),('Alacritty','alacritty'),('org.gnome.Calculator','org.kde.kcalc')]:
 for name in choices:
  if (appdir/(name+'.desktop')).is_file():
   apps.append(name);break
for i,app in enumerate(apps[:8]):
 items.append({'uid':'app'+str(i),'type':'app','app':app,'col':i%4,'row':2+i//4,'w':1,'h':1})
layout={'version':2,'columns':4,'rows':6,'transition':'slide','labels':True,'iconScale':1,'pages':[{'uid':'p0','items':items}]}
(root/'home.json').write_text(json.dumps(layout));print(json.dumps({'real_desktop_entries':apps}))
