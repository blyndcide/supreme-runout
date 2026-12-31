"""Exercise the optional CHD tool on disposable files without a ROM collection."""
import contextlib
import importlib.util
import io
from pathlib import Path
import signal
import tempfile
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('repack', 'tools/recompress-chds.py')
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)

with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    disc = folder/'Race day (USA).CHD'
    original = bytes(16) + b'cdlzcdzlcdfl' + bytes(4)
    converted = bytes(16) + b'zlibcdfl' + bytes(8)
    disc.write_bytes(original)
    other = folder/'save.srm'
    other.write_bytes(b'preserve')
    (folder/'link.chd').symlink_to(other)
    (folder/'nested').mkdir()
    (folder/'nested/other.chd').write_bytes(original)
    calls = []

    def metadata(args, **kwargs):
        checksum = 'b' if failure == 'different' and Path(args[-1]) != disc else 'a'
        return ('File Version: 5\nUnit Size: 2,448 bytes\nHunk Size: 19,584 bytes\n'
                'Logical size: 2,448 bytes\nSHA1: ' + 'a'*40 + '\nData SHA1: ' + checksum*40 + '\n')

    def execute(action, *args):
        calls.append(action)
        if action == 'copy':
            assert Path(args[1]) == disc and 'zlib,cdfl' in args
            Path(args[3]).write_bytes(converted)
            if failure == 'cancel':
                tool.terminate(signal.SIGTERM, None)
        elif action == 'verify':
            if failure == 'changed':
                disc.write_bytes(b'new content')
            if failure == 'verify':
                raise ValueError('Bad copy')

    with patch.object(tool.subprocess, 'check_output', metadata), patch.object(tool, 'run', execute):
        for failure in ['different','verify','changed']:
            disc.write_bytes(original)
            try:
                tool.recompress(disc)
            except ValueError:
                pass
            else:
                raise AssertionError(failure)
            assert disc.read_bytes() == (b'new content' if failure == 'changed' else original)
            assert not list(folder.glob('.runout-*'))
        failure = 'cancel'
        disc.write_bytes(original)
        try:
            tool.recompress(disc)
        except SystemExit as error:
            assert error.code == 128 + signal.SIGTERM
        else:
            raise AssertionError('Cancelled batch did not exit')
        assert disc.read_bytes() == original and not list(folder.glob('.runout-*'))
        failure = None
        disc.write_bytes(original)
        calls.clear()
        with patch.object(tool.sys, 'argv', ['recompress', str(folder)]), \
             patch.object(tool.shutil, 'which', return_value='chdman'), \
             contextlib.redirect_stdout(io.StringIO()):
            assert tool.main() == 0 and not calls
            tool.sys.argv.append('--replace')
            assert tool.main() == 0 and tool.main() == 0
        assert calls == ['copy','verify'] and disc.read_bytes() == converted
        assert (folder/'nested/other.chd').read_bytes() == original and other.read_bytes() == b'preserve'
print('PASS CHD preview, verification, in-place replacement, cancellation, retry and failed conversions')
