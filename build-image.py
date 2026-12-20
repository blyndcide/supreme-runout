"""Build a clean SD image from Git blobs. Never open a block device."""
import hashlib
import json
import shlex
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile

MIB = 1024 * 1024
TOTAL = 28000
SYSTEM = 1024
FAT = TOTAL - SYSTEM - 2
OUTPUT = Path('build/supreme-runout.img')


def run(*args, **kw):
    sp.run(args, check=True, **kw)


def git(*args):
    return sp.check_output(['git', *args])


def populate(root):
    expected = {}
    for line in git('show', ':runtime.sha256').decode().splitlines():
        digest, name = line.split('  ', 1)
        expected[name] = digest
    hashes = {}
    for group in ('SYSTEM', 'runtime'):
        entries = git('ls-files', '--stage', '-z', '--', group + '/')
        for item in entries.decode().rstrip('\0').split('\0'):
            meta, name = item.split('\t', 1)
            mode, blob, stage = meta.split()
            name = name.removeprefix(group + '/')
            if stage != '0':
                raise ValueError('Unmerged file: ' + name)
            if group == 'SYSTEM' and not (name == 'sdcard_update' or name.endswith(('.cfg', '.opt', '.rmp', '.sh'))):
                raise ValueError(name)
            path = root / name
            if mode not in ('100644', '100755') or not path.resolve().is_relative_to(root.resolve()) or path.exists():
                raise ValueError(name)
            data = git('cat-file', 'blob', blob)
            hashes[name] = hashlib.sha256(data).hexdigest()
            if group == 'runtime' and expected.pop(name, None) != hashes[name]:
                raise ValueError('Runtime mismatch: ' + name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            path.chmod(0o755 if name.endswith('.sh') or name in ('retroarch', 'sdl/menu', 'volkeys') else 0o644)
    if expected:
        raise ValueError('Missing runtime files: ' + str(expected))
    for name in ('roms flycast-lite/system/dc flycast-lite/saves flycast-lite/states '
                 '.config/retroarch saves states playlists/builtin assets').split():
        (root / name).mkdir(parents=True, exist_ok=True)
    return hashes


def blank(path, size):
    with path.open('xb') as f:
        f.truncate(size * MIB)


def filesystems(tmp):
    fat, system, root = tmp / 'fat', tmp / 'system.img', tmp / 'root'
    hashes = populate(root)
    blank(fat, FAT)
    run('mformat', '-i', fat, '-F', '-v', 'GAMES', '-c', '32', '-H', '2048', '::')
    platforms = 'dreamcast n64 psp ps1 mame2003 fbneo'.split()
    for folder in platforms + ['bios']:
        run('mmd', '-i', fat, '::/' + folder)
    for name in ('games.json', 'copy-games.sh'):
        item = tmp / name
        item.write_bytes(git('show', ':GAMES/' + name))
        run('mcopy', '-i', fat, item, '::/' + name)
    # Read literal destinations without executing the copier. Multiple arcade
    # archives can share a folder, and a game need not have artwork.
    catalog = json.loads((tmp / 'games.json').read_text())
    rows = (tmp / 'copy-games.sh').read_text().splitlines()
    folders = {shlex.split(row)[2] for row in rows if row.strip().startswith('copy ')} - {'bios'}
    if len(folders) != len(catalog) or {Path(f).name for f in folders} != set(catalog):
        raise ValueError('Game folder list does not match games.json')
    for folder in sorted(folders):
        platform, title = folder.split('/')
        if platform not in platforms or title in ('', '.', '..') or '\\' in title:
            raise ValueError(folder)
        run('mmd', '-i', fat, '::/' + folder)
    # Never copy the working directory: only tracked, per-game JPEGs.
    for name in git('ls-files', '-z', '--', 'GAMES/*/*/cover.jpg').decode().split('\0')[:-1]:
        _, platform, title, filename = Path(name).parts
        if f'{platform}/{title}' not in folders:
            raise ValueError(name)
        cover = tmp / filename
        data = git('show', ':' + name)
        if not data.startswith(b'\xff\xd8\xff'):
            raise ValueError('Not a JPEG: ' + name)
        cover.write_bytes(data)
        folder = f'::/{platform}/{title}'
        run('mcopy', '-i', fat, cover, folder + '/cover.jpg')
    # Only tracked portable presets; never copy local game data.
    for folder, suffix in [('ControlRemaps', 'rmp'), ('GameOverrides', 'cfg')]:
        run('mmd', '-i', fat, '::/' + folder)
        cores = set()
        for name in git('ls-files', '-z', '--', f'GAMES/{folder}/*/*.{suffix}').decode().split('\0')[:-1]:
            _, _, core, filename = Path(name).parts
            if core not in cores:
                run('mmd', '-i', fat, f'::/{folder}/{core}')
                cores.add(core)
            item = tmp / ('preset.' + suffix)
            item.write_bytes(git('show', ':' + name))
            run('mcopy', '-i', fat, item, f'::/{folder}/{core}/{filename}')
    run('fsck.fat', '-n', fat)
    blank(system, SYSTEM)
    # Match the older cabinet kernel. Fake ownership only inside the staging tree.
    features = ('none,has_journal,ext_attr,resize_inode,dir_index,filetype,extent,'
                'sparse_super,large_file,huge_file,dir_nlink,extra_isize')
    run('fakeroot', 'sh', '-ec', 'chown -R 0:0 "$1"; shift; exec "$@"', 'sh', root,
        'mke2fs', '-q', '-t', 'ext4', '-b', '4096', '-L', 'SYSTEM', '-O', features,
        '-E', 'lazy_itable_init=0,lazy_journal_init=0,root_owner=0:0', '-d', root, system)
    run('e2fsck', '-fn', system)
    return fat, system, hashes


def assemble(tmp, fat, system):
    image = tmp / OUTPUT.name
    blank(image, TOTAL)
    layout = (f'label: dos\nunit: sectors\n\n1 : start=2048, size={FAT*2048}, type=c\n'
              f'2 : start={(FAT+1)*2048}, size={(SYSTEM+1)*2048}, type=5\n'
              f'5 : start={(FAT+2)*2048}, size={SYSTEM*2048}, type=83\n')
    run('sfdisk', '--quiet', image, input=layout.encode())
    zero = bytes(MIB)
    with image.open('r+b') as dst:
        for part, offset in [(fat, 1), (system, FAT + 2)]:
            with part.open('rb') as src:
                while chunk := src.read(MIB):
                    if chunk != zero:
                        dst.seek(offset * MIB)
                        dst.write(chunk)
                    offset += 1
    run('sfdisk', '--verify', image)
    return image


def main():
    os.chdir(Path(__file__).resolve().parent)
    os.umask(0o022)
    if OUTPUT.exists() or OUTPUT.is_symlink():
        sys.exit(f'Move {OUTPUT} aside before rebuilding')
    OUTPUT.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUTPUT.parent) as directory:
        tmp = Path(directory)
        fat, system, hashes = filesystems(tmp)
        image = assemble(tmp, fat, system)
        run(sys.executable, '-E', 'tests/image.py', image)
        check = tmp / 'readback'
        check.mkdir()
        run('fakeroot', 'debugfs', '-R', f'rdump / {check}', f'{image}?offset={(FAT+2)*MIB}')
        actual = {str(f.relative_to(check)): hashlib.sha256(f.read_bytes()).hexdigest()
                  for f in check.rglob('*') if f.is_file()}
        if hashes != actual:
            raise ValueError('SYSTEM readback mismatch')
        os.link(image, OUTPUT)
        print(f'Verified {len(actual)} SYSTEM files: {OUTPUT.resolve()}')


if __name__ == '__main__':
    main()
