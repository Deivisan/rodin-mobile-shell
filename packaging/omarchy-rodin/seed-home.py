#!/usr/bin/env python3
"""Create an initial layout only in a new profile. Do not overwrite edits or uninstall anything."""
import configparser, json, os, pathlib
D = pathlib.Path(__file__).resolve().parent
def entries(appdirs,catalog):
    result=[]
    for group in catalog:
        for name in group:
            found=next((d/name for d in appdirs if (d/name).is_file()),None)
            if not found:continue
            cf=configparser.ConfigParser(interpolation=None, strict=False)
            try:
                cf.read(found,encoding='utf-8')
                e=cf['Desktop Entry']
                if e.get('Type')!='Application' or e.getboolean('NoDisplay',False) or e.getboolean('Hidden',False) or not e.get('Exec','').strip():continue
            except (OSError,UnicodeError,ValueError,configparser.Error,KeyError): continue
            result.append(name.removesuffix('.desktop'));break
    return result
def main():
    cfg=pathlib.Path(os.getenv('XDG_CONFIG_HOME') or pathlib.Path.home()/'.config')/'omarchy-mobile'
    cfg.mkdir(parents=True,exist_ok=True)
    p=cfg/'home.json'
    if p.exists():return
    data=os.getenv('XDG_DATA_DIRS') or '/usr/local/share:/usr/share'
    dirs=[pathlib.Path(os.getenv('XDG_DATA_HOME') or pathlib.Path.home()/'.local/share')/'applications']+[pathlib.Path(v)/'applications' for v in data.split(':') if v.startswith('/')]
    names=entries(dirs,json.loads((D/'daily.json').read_text()))
    # No duplicate clock widget; time is on the notch-safe status bar.
    items=[dict(uid='app'+str(i),type='app',app=v,col=i%4,row=1+i//4,w=1,h=1) for i,v in enumerate(names)]
    layout=dict(version=2,columns=4,rows=6,transition='slide',labels=True,iconScale=1,pages=[dict(uid='p0',items=items)])
    with p.open('x') as f:json.dump(layout,f,ensure_ascii=False)
    print(json.dumps({'desktop_entries':names}))
if __name__=='__main__':main()
