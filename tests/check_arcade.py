"""Check the pinned arcade inventory and exercise the reader on toy ZIPs."""
from contextlib import redirect_stdout
from hashlib import sha1
import importlib.util
from io import StringIO
from pathlib import Path
import shlex
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile
from zlib import crc32

spec = importlib.util.spec_from_file_location('checker', 'tools/check-arcade.py')
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)
sets = {name: (folder, members) for name, folder, members in checker.catalog()}
folders = {}
for row in Path('GAMES/copy-games.sh').read_text().splitlines():
    if row.strip().startswith('copy '):
        _, archive, dest, *_ = shlex.split(row)
        if dest.startswith(('fbneo/', 'mame2003/')):
            folders[archive] = dest
assert len(sets) == 25 and {name: s[0] for name, s in sets.items()} == folders
for archive, (folder, chips) in sets.items():
    assert chips
    for (size, crc), (sha, name) in chips.items():
        assert 0 < size <= 16 * 1024**2 and 0 < crc < 2**32 and name
        if folder.startswith('mame2003/'):
            assert len(sha) == 40 and len(bytes.fromhex(sha)) == 20
for archive, count in [('polepos', 37), ('polepos2', 42), ('outrun', 30), ('orunners', 17)]:
    assert len(sets[archive + '.zip'][1]) == count
print('PASS standalone arcade inventory covers the FBNeo and MAME 2003 copier entries')


def check(path, code, expect):
    out = StringIO()
    with patch.object(checker.sys, 'argv', ['check-arcade', str(path)]), redirect_stdout(out):
        assert checker.main() == code and expect in out.getvalue(), out.getvalue()


with TemporaryDirectory() as temp:
    folder = Path(temp)
    root = folder / 'GAMES'
    dest = root / 'mame2003' / 'Test'
    dest.mkdir(parents=True)
    chip = b'test only'
    expected = {(len(chip), crc32(chip)): (sha1(chip).hexdigest(), 'test.rom')}
    game = dest / 'Test.ZIP'
    with ZipFile(game, 'w') as f:
        f.writestr('old-name.bin', chip)
        f.writestr('extra', b'ignored')
    original = game.read_bytes()
    (folder / 'test.zip').symlink_to(game)
    with patch.object(checker, 'catalog', return_value=[('test.zip', 'mame2003/Test', expected)]):
        for path in (root, dest, game):
            check(path, 0, '1 of 1')
        check(folder, 2, 'No recognized')
        assert game.read_bytes() == original
        wrong = {next(iter(expected)): ('0' * 40, 'test.rom')}
        assert checker.missing(game, wrong) == ['test.rom']
        game.write_bytes(original.replace(chip, b'X' * len(chip)))
        check(root, 1, 'READ ERROR')
        with ZipFile(game, 'w') as f:
            f.writestr('test.rom', b'wrong')
        check(game, 1, 'test.rom')
        game.write_bytes(b'invalid')
        check(root, 1, 'READ ERROR')
print('PASS arcade ZIP checks cover CRC, SHA-1, alternate names, damaged files and links')
