"""Allocate the first free visible name and matching resources under the installer lock."""
from pathlib import Path
import itertools,os,re
def slots(home,root=Path('/')):
    roots=[root/'usr/share',root/'usr/local/share',home/'.local/share']
    dirs=[p/k for p in roots for k in ('wayland-sessions','xsessions')]
    names=set()
    for d in dirs:
        for p in d.glob('*.desktop'):
            if not p.is_file():continue
            for line in p.read_text(errors='replace').splitlines():
                if re.match(r'^Name(?:\[.*?\])?=',line):
                    names.add(line.split('=',1)[1].strip().casefold())
    for i in itertools.count(1):
        title='Umbra' if i==1 else f'Umbra {i}'
        slug='umbra' if i==1 else f'umbra-{i}'
        exe=slug+'-session'
        entry=slug+'.desktop'
        conflicts=[d/entry for d in dirs]+[root/'usr/local/bin'/exe,root/'usr/bin'/exe,home/'.local/share'/exe]
        if title.casefold() not in names and not any(os.path.lexists(p) for p in conflicts):
            return title,slug
