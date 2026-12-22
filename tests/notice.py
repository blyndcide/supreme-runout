"""Exercise only the GAMES mount block, with a fake mount in a private directory."""
from pathlib import Path
import os
import shlex
import subprocess
import tempfile

name = 'INSERT IN CABINET TO EXPAND STORAGE.txt'
original = (Path('GAMES') / name).read_bytes()
hook = Path('SYSTEM/sdcard_update.sh').read_text()
shell = shlex.split(os.environ.get('TEST_CABINET_SHELL', '/bin/sh'))
start = hook.index('if mount -t vfat')
block = hook[start:hook.index('/bin/sh /mnt/sdl/bios.sh', start)]
block = block.replace('/mnt/', './').replace('/dev/mmcblk0p1', './fake-card')
mock = """
mode=$1
mount() {
    case "$4" in
        rw,*utf8) [ "$mode" = utf8 ] ;;
        rw,*) [ "$mode" = fallback ] ;;
        ro,*) [ "$mode" = readonly ] ;;
    esac
}
"""

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    games = root / 'roms'
    games.mkdir()
    notice = games / name
    reference = root / 'expand-notice.txt'
    marker = root / 'expand.pending'
    other = games / 'notes.txt'
    other.write_bytes(original)

    def boot(mode):
        subprocess.run([*shell, '-c', mock + block, 'check', mode], cwd=root, check=True)
        assert other.read_bytes() == original

    notice.write_bytes(original)
    boot('utf8')  # Standard image has no reference copy.
    assert notice.exists()
    reference.write_bytes(original)
    marker.touch()
    boot('utf8')
    assert notice.exists() and marker.exists()
    marker.unlink()
    boot('readonly')
    assert notice.exists() and reference.exists()
    boot('fallback')
    assert not notice.exists() and not reference.exists()
    reference.write_bytes(original)
    notice.write_bytes(b'Owner edits')
    boot('utf8')
    assert notice.read_bytes() == b'Owner edits'
    notice.unlink()
    boot('utf8')
    assert not notice.exists() and not reference.exists()
    notice.write_bytes(original)
    reference.write_bytes(original)
    boot('utf8')
    assert not notice.exists() and not reference.exists()
print('PASS compact notice cleanup, pending setup, read-only retry and owner edits')
