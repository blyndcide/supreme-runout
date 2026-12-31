"""Run the ARM selector with the board libraries and a complete placeholder library."""
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess as sp
import tempfile

with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    lib = os.environ['LIBROOT']
    root = work/'roms'
    root.mkdir()
    for name in ('games.json','ControlRemaps','GameOverrides'):
        source = Path('GAMES')/name
        if source.is_dir():
            shutil.copytree(source, root/name)
        else:
            shutil.copy(source,root/name)
    for line in Path('GAMES/copy-games.sh').read_text().splitlines():
        if not line.strip().startswith('copy '):
            continue
        _,name,folder,*rename = shlex.split(line)
        if folder=='bios' or folder.startswith('samples/'):
            continue
        target = root/folder
        target.mkdir(parents=True, exist_ok=True)
        (target/(rename[0] if rename else name)).touch()
        shutil.copy(Path('GAMES')/folder/'cover.jpg',target)
    shutil.copy('runtime/sdl/menu.ttf',work)
    shutil.copy('SYSTEM/sdl/controls.json',work)
    count = len(json.loads((root/'games.json').read_text()))
    sp.run([os.environ['QEMU_ARM'],'-L',lib,'-E',f'LD_LIBRARY_PATH={lib}/lib:{lib}/usr/lib',
            Path('build/panel').resolve(),root,str(count)], cwd=work,check=True,timeout=300)
