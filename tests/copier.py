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
    racers = {
        'bigrun': 'fbneo/Big Run', 'f1en': 'fbneo/F1 Exhaust Note',
        'fullthrl': 'fbneo/Full Throttle', 'hangon1': 'fbneo/Hang-On',
        'hangonjr': 'fbneo/Hang-On Jr', 'hotchase': 'fbneo/Hot Chase',
        'konamigt': 'fbneo/Konami GT', 'pdrift': 'fbneo/Power Drift',
        'slipstrmh': 'fbneo/Slip Stream', 'shangon': 'fbneo/Super Hang-On',
        'suzuka8h': 'fbneo/Suzuka 8 Hours',
        'superchs': 'mame2003/Super Chase - Criminal Termination',
        'wecleman': 'mame2003/WEC Le Mans 24',
    }
    for game in racers:
        (src / (game + '.zip')).write_text(game)
    for name in ['calspeed.z64', 'mk64.z64', 'sonicr.cdi', 'crazytaxi.chd', 'nested/fzerox.z64', 'Diddy Kong Racing.z64', 'daytona.cdi', 'Re-Volt (PS1).chd', 'random.zip']:
        (src / name).write_bytes(b'game')
    # A source folder can contain an older split collection alongside the new ZIPs.
    for game in ('outrun', 'orunners', 'radr', 'chasehq', 'contcirc', 'dblaxle',
                 'polepos', 'polepos2', 'polepos1', 'poleposa', 'poleps2a', 'poleps2b',
                 'namco51', 'namco52', 'namco53', 'namco54', 'namco62'):
        (src / (game + '.zip')).write_bytes(b'game')
    trial = {'offroad.zip': 'mame2003/Super Off Road', 'csprint.zip': 'mame2003/Championship Sprint',
             'spyhunt2.zip': 'mame2003/Spy Hunter II', 'wgp.zip': 'mame2003/World Grand Prix',
             'Wave Race 64.z64': 'n64/Wave Race 64', 'Hydro Thunder.z64': 'n64/Hydro Thunder (N64)'}
    for f in trial:
        (src / f).write_text(f)
    racing = 'Racing (USA) (En,Fr,Es).chd'
    (src / racing).write_bytes(b'game')
    (src / 'scph5501.bin').write_bytes(bytes(524288))
    (src / 'dc_boot.bin').write_bytes(bytes(2097152))
    for wav in ('pp2_17.wav', 'pp2_18.wav', 'unrelated.wav'):
        (src / wav).write_text(wav)
    def run():
        subprocess.run(['sh', script], input=f'{src}\ny\n\n', text=True, check=True)
    run()
    for f, folder in trial.items():
        assert (card / folder / f).read_text() == f
        if f.endswith('.zip'):
            remap = Path('GAMES/ControlRemaps/MAME 2003 (0.78)') / (Path(f).stem + '.rmp')
            assert 'input_player1_btn_b = "2"' in remap.read_text()
    for game, folder in racers.items():
        assert (card / folder / (game + '.zip')).read_text() == game
        core = 'FinalBurn Neo' if folder.startswith('fbneo/') else 'MAME 2003 (0.78)'
        remap = Path('GAMES/ControlRemaps') / core / (game + '.rmp')
        settings = dict(line.split(' = ') for line in remap.read_text().splitlines())
        assert settings['input_player1_analog_dpad_mode'] == '"0"'
        buttons = {'b': 2}  # Left orange inserts a coin.
        if game == 'f1en':
            buttons.update(up=10, down=11)
        elif game not in ('shangon', 'hangon1', 'hangonjr', 'suzuka8h'):
            buttons.update(up=14, down=15)
        if game in ('fullthrl', 'bigrun'):
            buttons.update(a=0, x=-1)
        if game == 'shangon':
            buttons.update(down=0, x=-1)
        if game == 'superchs':
            buttons.update(l2=1, r2=0, a=9, x=-1)
        if game == 'wecleman':
            buttons.update(l2=1, r2=-1, x=-1)
        for key, value in buttons.items():
            assert settings['input_player1_btn_' + key] == f'"{value}"', (game, key)
    print('PASS 13 arcade ZIP destinations, analog wheel mode, shifters and buttons')
    for name in ['n64/California Speed/calspeed.z64', 'dreamcast/Sonic R/sonicr.cdi', 'n64/Mario Kart 64/mk64.z64', 'dreamcast/Crazy Taxi/crazytaxi.chd',
                 'fbneo/Out Run (Rev B)/outrun.zip', 'bios/scph5501.bin', 'bios/dc_boot.bin']:
        assert (card / name).is_file(), name
    assert (card / 'ps1/Re-Volt (PS1)/Re-Volt (USA).chd').is_file()
    assert (card / 'ps1/Racing (A1 Games)' / racing).is_file()
    for core in ('fbneo', 'mame2003'):
        folders = {p.name for p in (Path('GAMES') / core).iterdir() if p.is_dir() and not p.name.startswith('.')}
        assert {p.name for p in (card / core).iterdir()} == folders
        for title in folders:
            assert len(list((card / core / title).glob('*.zip'))) == 1, title
    for title, filename in [('Pole Position', 'polepos.zip'), ('Pole Position II', 'polepos2.zip')]:
        assert (card / 'mame2003' / title / filename).is_file()
    print('PASS one standalone ZIP per arcade game, no split companions or alternate sets')
    sounds = card / 'samples/polepos'
    assert {w.relative_to(card) for w in card.rglob('*.wav')} == {
        Path('samples/polepos/pp2_17.wav'), Path('samples/polepos/pp2_18.wav')}
    for wav in sounds.glob('*.wav'):
        assert wav.read_text() == wav.name
    print('PASS one shared pair of Pole Position sound effects')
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
