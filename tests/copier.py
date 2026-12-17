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
    for name in ['mk64.z64', 'crazytaxi.chd', 'nested/fzerox.z64', 'Diddy Kong Racing.z64', 'daytona.cdi', 'Re-Volt (PS1).chd', 'namco51.zip', 'outrun.zip', 'random.zip']:
        (src / name).write_bytes(b'game')
    (src / 'scph5501.bin').write_bytes(bytes(524288))
    (src / 'dc_boot.bin').write_bytes(bytes(2097152))
    def run():
        subprocess.run(['sh', script], input=f'{src}\ny\n\n', text=True, check=True)
    run()
    for name in ['n64/Mario Kart 64/mk64.z64', 'dreamcast/Crazy Taxi/crazytaxi.chd',
                 'fbneo/Out Run (Rev B)/outrun.zip', 'bios/scph5501.bin', 'bios/dc_boot.bin']:
        assert (card / name).is_file(), name
    assert (card / 'ps1/Re-Volt (PS1)/Re-Volt (USA).chd').is_file()
    for title in ('Pole Position', 'Pole Position II'):
        assert (card / 'mame2003' / title / 'namco51.zip').is_file()
    for name in ('random.zip', 'fzerox.z64', 'diddyracing.z64', 'daytona.cdi'):
        assert not list(card.rglob(name)), name
    (src / 'crazytaxi.chd').write_bytes(b'changed')
    run()
    assert (card / 'dreamcast/Crazy Taxi/crazytaxi.chd').read_bytes() == b'game'
