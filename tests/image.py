"""Check a built image without mounting it or trusting host build files."""
import json
import subprocess as sp
import sys
from pathlib import Path

NOTICE = 'INSERT IN CABINET TO EXPAND STORAGE.txt'


def out(*cmd):
    return sp.check_output(cmd, text=True, stderr=sp.PIPE)


def verify(image):
    assert image.is_file(), 'missing flashable image'
    table = json.loads(out('sfdisk', '-J', image))['partitiontable']
    assert table['label'] == 'dos' and table['sectorsize'] == 512
    fat, ext, system = table['partitions']
    assert [part['type'] for part in (fat, ext, system)] == ['c', '5', '83']
    assert system['node'].endswith('5') and fat['node'].endswith('1')
    compact = ext['start'] == 2048
    assert system['start'] == ext['start'] + 2048
    assert ext['size'] == system['size'] + 2048
    if compact:
        assert system['size'] == 512*2048 and fat['start'] == 514*2048
        assert fat['size'] == 1026*2048
        assert image.stat().st_size == 1540*1024**2
    else:
        assert fat['start'] == 2048 and ext['start'] == fat['start'] + fat['size']
        assert system['start'] + system['size'] == image.stat().st_size // 512
        assert image.stat().st_size <= 30_000_000_000
    drive = f"{image}@@{fat['start'] * 512}"
    names = set(out('mdir', '-b', '-i', drive, '::/').lower().splitlines())
    root_files = {'games.json', 'copy-games.sh'}
    if compact:
        root_files.add(NOTICE)
    assert names == {'::/' + f.lower() for f in root_files} | {'::/' + d + '/' for d in
                     'bios samples dreamcast n64 psp ps1 mame2003 fbneo controlremaps gameoverrides'.split()}, names
    entries = out('mdir', '-b', '-s', '-i', drive, '::/').splitlines()
    assert [x.lower() for x in entries if x.lower().startswith('::/bios/')] == ['::/bios/']
    assert {x for x in entries if x.startswith('::/samples/')} == {'::/samples/', '::/samples/polepos/'}
    assert out('mtype', '-i', drive, '::/copy-games.sh') == Path('GAMES/copy-games.sh').read_text()
    assert json.loads(out('mtype', '-i', drive, '::/games.json')) == json.loads(Path('GAMES/games.json').read_text())
    catalog = json.loads(Path('GAMES/games.json').read_text())
    files = {line[3:] for line in entries
             if line.startswith('::/') and not line.endswith('/')}
    folders = [entry[3:-1] for entry in entries if entry.endswith('/') and entry.count('/') == 3
               and not entry.startswith(('::/ControlRemaps/', '::/GameOverrides/', '::/samples/'))]
    assert len(folders) == len(catalog), (len(folders), len(catalog))
    assert {Path(name).name for name in folders} == set(catalog)
    tracked = out('git', 'ls-files', '-z', '--', 'GAMES').strip('\0').split('\0')
    source_dirs = {str(parent.relative_to('GAMES')) for name in tracked
                   for parent in Path(name).parents if len(parent.parts) > 1}
    image_dirs = {entry[3:-1] for entry in entries if entry.endswith('/')}
    assert source_dirs == image_dirs, sorted(source_dirs ^ image_dirs)
    print(f'PASS {len(folders)} preconfigured game folders and Git directory parity')
    remaps = {name[6:] for name in tracked if name.startswith('GAMES/ControlRemaps/') and name.endswith('.rmp')}
    assert remaps and {name for name in files if name.startswith('ControlRemaps/')} == remaps
    for name in remaps:
        assert sp.check_output(['mtype', '-i', drive, '::/' + name]) == sp.check_output(['git', 'show', ':GAMES/' + name]), name
    print(f'PASS {len(remaps)} FAT32 remaps match source')
    overrides = {name[6:] for name in tracked if name.startswith('GAMES/GameOverrides/') and name.endswith('.cfg')}
    assert overrides and {name for name in files if name.startswith('GameOverrides/')} == overrides
    for name in overrides:
        assert sp.check_output(['mtype', '-i', drive, '::/' + name]) == sp.check_output(['git', 'show', ':GAMES/' + name]), name
    print(f'PASS {len(overrides)} per-game overrides match source')
    covers = files - root_files - remaps - overrides
    expected = {name.removeprefix('GAMES/') for name in
                out('git', 'ls-files', '--', 'GAMES/*/*/cover.jpg').splitlines()}
    assert covers == expected, covers ^ expected
    assert {Path(name).parent.name for name in covers} <= set(catalog)
    for name in covers:
        assert Path(name).name == 'cover.jpg', name
        data = sp.check_output(['mtype', '-i', drive, '::/' + name])
        assert data == sp.check_output(['git', 'show', ':GAMES/' + name]), name
    print(f'PASS {len(covers)} covers and no ROMs or BIOS files')
    block = f"{image}?offset={system['start'] * 512}"
    shader_dir = 'system/Mupen64plus/shaders'
    tracked_shaders = {Path(p).name for p in
                       out('git', 'ls-files', '--', f'runtime/{shader_dir}/').splitlines()}
    listing = out('debugfs', '-R', f'ls -p /{shader_dir}', block)
    shipped = {line.split('/')[5] for line in listing.splitlines() if line} - {'.', '..'}
    assert shipped == tracked_shaders, shipped ^ tracked_shaders
    keys = {name for name in shipped if name.endswith('.keys')}
    binaries = {name for name in shipped if name.endswith('.shaders')}
    assert len(keys) == sum(folder.startswith('n64/') for folder in folders)
    assert len(binaries) == 4 and shipped == keys | binaries
    for name in shipped:
        data = sp.check_output(['debugfs', '-R', f'cat /{shader_dir}/{name}', block], stderr=sp.PIPE)
        assert data == sp.check_output(['git', 'show', f':runtime/{shader_dir}/{name}']), name
    print(f'PASS {len(keys)} N64 shader lists and {len(binaries)} Mali caches match source')
    for name in ('cores/ppsspp_libretro.so', 'system/PPSSPP/ULUS10025.glshadercache'):
        data = sp.check_output(['debugfs', '-R', f'cat /{name}', block], stderr=sp.PIPE)
        assert data == sp.check_output(['git', 'show', f':runtime/{name}']), name
    print('PASS packaged PPSSPP core and Burnout Legends shader list match source')
    saves = 'flycast-lite/saves/reicast'
    listing = out('debugfs', '-R', f'ls -p /{saves}', block)
    names = {line.split('/')[5] for line in listing.splitlines() if line} - {'.', '..'}
    assert names == {f'{game}.zip.{ext}' for game in ('ftspeed', 'maxspeed')
                     for ext in ('nvmem', 'nvmem2')}
    for name in names:
        data = sp.check_output(['debugfs', '-R', f'cat /{saves}/{name}', block], stderr=sp.PIPE)
        assert data == sp.check_output(['git', 'show', f':runtime/{saves}/{name}']), name
    print('PASS both Atomiswave calibration pairs match source')
    if compact:
        notice = (Path('GAMES') / NOTICE).read_bytes()
        assert notice and NOTICE in files
        assert sp.check_output(['mtype', '-i', drive, '::/' + NOTICE]) == notice
        assert sp.check_output(['debugfs', '-R', 'cat /expand-notice.txt', block],
                               stderr=sp.PIPE) == notice
        assert NOTICE in out('debugfs', '-R', 'cat /sdcard_update.sh', block)
        print('PASS original setup notice on GAMES and matching SYSTEM copy')
        with image.open('rb') as f:
            mbr = f.read(512)
            f.seek(1024**2)
            ebr = f.read(512)
            f.seek(fat['start'] * 512)
            boot = f.read(512)
        assert boot[13] == 16 and int.from_bytes(boot[36:40], 'little') == 524288
        assert sp.check_output(['debugfs','-R','cat /expand.pending',block],
                               stderr=sp.PIPE) == mbr + ebr + boot
        assert '0755' in out('debugfs','-R','stat /first-boot',block)
        assert sp.check_output(['debugfs','-R','cat /first-boot',block],
                               stderr=sp.PIPE) == sp.check_output(['git','show',':runtime/first-boot'])
        assert '/mnt/first-boot --cabinet' in out('debugfs','-R','cat /sdcard_update.sh',block)
        print('PASS compact image geometry, first boot program and matching marker')
    else:
        for name in ('expand.pending', 'expand-notice.txt', 'first-boot'):
            assert 'Inode:' not in out('debugfs', '-R', 'stat /' + name, block)
    guides = sp.check_output(['debugfs','-R','cat /sdl/controls.json',block],stderr=sp.PIPE)
    assert guides == sp.check_output(['git','show',':SYSTEM/sdl/controls.json'])
    assert len(json.loads(guides)['games']) == len(catalog)
    assert sp.check_output(['debugfs','-R','cat /sdl/menu',block],stderr=sp.PIPE) == sp.check_output(
        ['git','show',':runtime/sdl/menu'])
    print('PASS ARM selector and all cabinet guides on SYSTEM')
    assert 'Inode:' not in out('debugfs', '-R', 'stat /remaps', block)
    assert 'Inode:' not in out('debugfs', '-R', 'stat /cores/flycast_libretro.so', block)
    assert 'Inode:' not in out('debugfs', '-R', 'stat /demo-enabled', block)
    for script in ('sdcard_update.sh', 'sdl/frontend.sh', 'sdl/run.sh', 'sdl/bios.sh'):
        assert out('debugfs', '-R', 'cat /' + script, block) == out('git', 'show', ':SYSTEM/' + script), script
    for file in ('sdcard_update.sh', 'sdl/menu', 'sdl/demo', 'retroarch', 'volkeys', 'sdl/frontend.sh', 'sdl/run.sh'):
        stat = out('debugfs', '-R', 'stat /' + file, block)
        assert '0755' in stat and stat.split('User:')[1].split()[0] == '0', (file, stat)
    for file in ['sdcard_update', 'sdl/menu.ttf', 'roms', 'flycast-lite/flycast_libretro.so',
                 'flycast-lite/system/dc', 'flycast-lite/shader-pool/program-39.bin', 'system/PPSSPP/compat.ini', 'saves', 'states'] + [
            'cores/' + name + '_libretro.so' for name in 'ppsspp mupen64plus_next pcsx_rearmed fbneo mame2003'.split()]:
        assert 'Inode:' in out('debugfs', '-R', 'stat /' + file, block), file
    assert out('debugfs', '-R', 'cat /retroarch.cfg', block) == Path('SYSTEM/retroarch.cfg').read_text()
    print('PASS on-disk partitions, game folders, boot scripts, ARM runtime and settings')


if __name__ == '__main__':
    verify(Path(sys.argv[1]))
