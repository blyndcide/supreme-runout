"""Exercise the SD layout with placeholders, never real ROMs or firmware."""
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import tempfile

name = 'Crazy Taxi (NAOMI)'
rom = f'dreamcast/{name}/crzytaxi.zip'
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    card = root / 'roms'
    card.mkdir()
    src = root / 'input'
    src.mkdir()
    copier = shutil.copy('GAMES/copy-games.sh', card)
    shutil.copy('GAMES/games.json', card)
    for file in ('crzytaxi.zip', 'naomi.zip', 'unrelated.zip'):
        (src / file).write_bytes(b'PK-test')
    sp.run(['sh', copier], input=f'{src}\ny\n\n', text=True, check=True, stdout=sp.PIPE)
    assert (card / rom).is_file(), 'NAOMI game not copied'
    assert not list(card.rglob('unrelated.zip'))
    assert json.loads((card / 'games.json').read_text())[name]['rom'] == 'crzytaxi.zip'
    lite = root / 'flycast-lite'
    dc = lite / 'system/dc'
    dc.mkdir(parents=True)
    for _ in range(2):
        sp.run(['sh', 'SYSTEM/sdl/bios.sh', root], check=True)
        assert (dc / 'naomi.zip').read_bytes() == b'PK-test'
        (card / 'bios/naomi.zip').write_bytes(b'PK-changed')
    shutil.copy('SYSTEM/flycast-lite/lite.cfg', lite)
    (lite / 'flycast_libretro.so').touch()
    shutil.copytree('SYSTEM/config/FlycastLite', root / 'config/FlycastLite')
    frontend = root / 'retroarch'
    frontend.write_text('#!/bin/sh\necho "$FLYCAST_PROFILE_DIR|$NAOMI_BOOT_CACHE|$NAOMI_COLD_CACHE|$@"\n')
    frontend.chmod(0o755)
    def launch(path):
        return sp.check_output(['sh', 'SYSTEM/sdl/run.sh', 'flycast-lite', 'native', path],
                               env=dict(os.environ, TEST_ROOT=tmp), text=True).strip().split('|')
    pool, boot, cold, args = launch(rom)
    assert pool == str(lite / 'shader-pool') and boot == str(lite / 'taxi-boot.v1')
    assert cold == str(lite / 'taxi-cold.v1') and args.endswith(str(card / rom))
    assert '640x480' in (root / 'naomi-640x480.opt').read_text()
    (card / 'dreamcast/other.chd').touch()
    assert launch('dreamcast/other.chd')[:3] == [pool, '', '']
cache = Path('runtime/flycast-lite/shader-pool')
assert set(cache.iterdir()) == {cache / f'program-{i}.bin' for i in range(40)}
print('PASS NAOMI import, shared shader pool, launch and cache isolation')
