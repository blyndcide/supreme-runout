#!/usr/bin/env python3
"""Recompress a folder of CD and GD-ROM CHDs with the standard MAME chdman tool."""
import argparse
import os
from pathlib import Path
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile


def info(path):
    text = subprocess.check_output(['chdman', 'info', '-i', path], text=True, errors='replace')
    fields = dict(re.findall(r'^(SHA1|Data SHA1|Logical size|Hunk Size|Unit Size|File Version):[ \t]*(.*)$',
                             text, re.MULTILINE))
    if (fields.get('File Version') != '5' or fields.get('Unit Size', '').replace(',', '') != '2448 bytes'
            or not all(re.fullmatch('[0-9a-fA-F]{40}', fields.get(k, '')) for k in ('SHA1', 'Data SHA1'))):
        raise ValueError('Expected a version 5 CD or GD-ROM CHD with both checksums')
    with path.open('rb') as f:
        f.seek(16)
        codecs = f.read(16)
    return fields, codecs


def run(*args):
    result = subprocess.run(['chdman', *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, errors='replace')
    if result.returncode:
        raise ValueError(f'chdman {args[0]} failed. ' + ' '.join(result.stdout.splitlines()[-2:]))


def recompress(path):
    initial = path.lstat()
    if not stat.S_ISREG(initial.st_mode):
        raise ValueError('Expected a regular file')
    before, codecs = info(path)
    # Standard zlib for data, with the CD FLAC option for audio tracks.
    target = b'zlibcdfl' + bytes(8)
    if codecs in (target, b'zlib' + bytes(12)):
        return 'Already zlib'
    with tempfile.TemporaryDirectory(prefix='.runout-', dir=path.parent) as tmp:
        new = Path(tmp) / 'disc.chd'
        run('copy', '-i', path, '-o', new, '-c', 'zlib,cdfl', '-np', '6')
        run('verify', '-i', new)
        if info(new) != (before, target):
            raise ValueError('Disc checksums, geometry or compression did not match')
        new.chmod(stat.S_IMODE(initial.st_mode) & 0o777)
        with new.open('rb') as f:
            os.fsync(f.fileno())
        current = path.lstat()
        if (not os.path.samestat(initial, current) or current.st_size != initial.st_size
                or current.st_mtime_ns != initial.st_mtime_ns or current.st_ctime_ns != initial.st_ctime_ns):
            raise ValueError('The original changed during conversion')
        # The temporary directory is on the same filesystem. One rename
        # publishes the verified copy without an interval of missing content.
        os.replace(new, path)
    return 'Verified and replaced'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path, help='Folder containing the CHDs')
    parser.add_argument('--replace', action='store_true', help='Replace each file only after verification')
    args = parser.parse_args()
    if not args.folder.is_dir():
        parser.error('Choose a folder containing CHDs')
    if args.replace and not shutil.which('chdman'):
        parser.error('Install MAME chdman and add it to PATH')
    files = sorted((p for p in args.folder.absolute().iterdir()
                    if p.suffix.lower() == '.chd' and not p.is_symlink() and p.is_file()),
                   key=lambda p: p.name.casefold())
    if not args.replace:
        for path in files:
            print(path.name)
        print(f'Found {len(files)} CHDs. Add --replace to recompress them in place.')
        return 0
    failed = converted = 0
    for i, path in enumerate(files, 1):
        print(f'[{i}/{len(files)}] {path.name}', flush=True)
        try:
            status = recompress(path)
            converted += status == 'Verified and replaced'
            print(status, flush=True)
        except (OSError, ValueError, subprocess.CalledProcessError) as error:
            print(f'Skipped {path.name}. {error}', file=sys.stderr, flush=True)
            failed += 1
    print(f'{converted} replaced, {len(files)-converted-failed} already zlib, {failed} failed')
    return int(bool(failed))


def terminate(signum, _frame):
    # Unwind TemporaryDirectory and stop chdman if a batch is cancelled.
    raise SystemExit(128 + signum)


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, terminate)
    sys.exit(main())
