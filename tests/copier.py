from pathlib import Path
import shutil, subprocess, tempfile

with tempfile.TemporaryDirectory() as tmp:
    card = Path(tmp) / 'GAMES'
    src = Path(tmp) / 'My collection'
    card.mkdir()
    (src / 'nested').mkdir(parents=True)
    shutil.copy('GAMES/games.json', card)
    assert Path('GAMES/copy-games.sh').exists(), 'missing copier script'
    script = shutil.copy('GAMES/copy-games.sh', card)
    for name in ['calspeed.z64', 'mk64.z64', 'sonicr.cdi', 'crazytaxi.chd', 'nested/fzerox.z64', 'Diddy Kong Racing.z64', 'daytona.cdi', 'Re-Volt (PS1).chd', 'namco51.zip', 'outrun.zip', 'random.zip']:
        (src / name).write_bytes(b'game')
    racing = 'Racing (USA) (En,Fr,Es).chd'
    (src / racing).write_bytes(b'game')
    (src / 'scph5501.bin').write_bytes(bytes(524288))
    (src / 'dc_boot.bin').write_bytes(bytes(2097152))
    def run():
        subprocess.run(['sh', script], input=f'{src}\ny\n\n', text=True, check=True)
    run()
    for name in ['n64/California Speed/calspeed.z64', 'dreamcast/Sonic R/sonicr.cdi', 'n64/Mario Kart 64/mk64.z64', 'dreamcast/Crazy Taxi/crazytaxi.chd',
                 'fbneo/Out Run (Rev B)/outrun.zip', 'bios/scph5501.bin', 'bios/dc_boot.bin']:
        assert (card / name).is_file(), name
    assert (card / 'ps1/Re-Volt (PS1)/Re-Volt (USA).chd').is_file()
    assert (card / 'ps1/Racing (A1 Games)' / racing).is_file()
    for title in ('Pole Position', 'Pole Position II'):
        assert (card / 'mame2003' / title / 'namco51.zip').is_file()
    for name in ('random.zip', 'fzerox.z64', 'diddyracing.z64', 'daytona.cdi'):
        assert not list(card.rglob(name)), name
    empty = card / 'fbneo/Out Run (Rev B)/outrun.zip'
    empty.write_bytes(b'')
    (src / 'crazytaxi.chd').write_bytes(b'changed')
    run()
    assert empty.read_bytes() == b'game', 'empty ZIP was skipped'
    import os
    sync = Path(tmp) / 'sync'
    def fault(body):
        empty.write_bytes(b'')
        sync.write_text('#!/bin/sh\nif [ "$1" = --help ]; then echo --file-system; exit 0; fi\n' + body + '\n')
        sync.chmod(0o755)
        result = subprocess.run(['sh', script], input=f'{src}\ny\n', text=True,
                                env=dict(os.environ, PATH=tmp + ':' + os.environ['PATH'], DEST=str(empty)),
                                capture_output=True)
        assert result.returncode and 'Done.' not in result.stdout, result
        return result
    fault('exit 1')
    assert 'outrun.zip' in fault('printf x > "$DEST"').stderr
    empty.write_bytes(b'')
    (src / 'outrun.zip').write_bytes(b'')
    assert 'Empty source' in fault('exit 0').stderr
    (src / 'outrun.zip').write_bytes(b'game')
    run()
    assert (card / 'dreamcast/Crazy Taxi/crazytaxi.chd').read_bytes() == b'game'
