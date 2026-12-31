"""Verify shared Flycast shaders and N64 presets without a GPU or game files."""
import os
from pathlib import Path
import shlex
import struct
import subprocess as sp
import tarfile
import tempfile

with tempfile.TemporaryDirectory() as work:
    with tarfile.open('sources/flycast.tar.gz') as archive:
        header = archive.extractfile('flycast/core/rend/gles/shader_profile.h')
        Path(work, 'shader_profile.h').write_bytes(header.read())
    test = r'''
#include "shader_profile.h"
#include <cassert>
using namespace runout;

int main() {
    // Order of the existing Mali program-N.bin files, independent of the core.
    const unsigned shipped[] = {
        0x0050, 0x0110, 0x0130, 0x0140, 0x0150, 0x0340, 0x0350, 0x1000,
        0x1010, 0x1040, 0x1100, 0x1110, 0x1140, 0x1150, 0x1200, 0x1210,
        0x1300, 0x1310, 0x1340, 0x1350, 0x2140, 0x3350, 0x4140, 0x0000,
        0x0040, 0x0100, 0x0300, 0x0310, 0x1050, 0x1130, 0x2000, 0x3110,
        0x3130, 0x3150, 0x3300, 0x3310, 0x3340, 0x5100, 0x5110, 0x5150,
        0x2050, 0x1102, 0x1112,
    };
    static_assert(poolSize == 43, "Unexpected shared shader count");
    static_assert(sizeof(shipped) / sizeof(shipped[0]) == poolSize, "Incomplete slot list");
    for (unsigned i = 0; i < poolSize; ++i) {
        assert(pool[i] == shipped[i]);
        assert(pool[i] < 0x8000 && !(pool[i] & 0xc80));
        for (unsigned j = 0; j < i; ++j)
            assert(pool[i] != pool[j]);
    }
}
'''
    sp.run([*shlex.split(os.environ.get('CXX', 'c++')), '-std=c++11', '-x', 'c++',
            '-', '-o', 'test'], cwd=work, input=test, text=True, check=True)
    sp.run(['./test'], cwd=work, check=True)
core = Path('runtime/flycast-lite/flycast_libretro.so').read_bytes()
for marker in (b'pool-v2.keys', b'pending.tmp', b'RUNOUT_PRECOMPILE', b'-program-', b'warm43.'):
    assert marker not in core, marker
print('PASS 43 shared Flycast shaders, stable slot order and read-only pool')

# Validate the data actually shipped, including the binary payload checksums.
pool = Path('runtime/flycast-lite/shader-pool')
signatures = set()
for slot in range(43):
    data = (pool / f'program-{slot}.bin').read_bytes()
    source, checksum, fmt, length = struct.unpack_from('<QQII', data)
    assert source not in signatures, slot
    signatures.add(source)
    assert fmt == 0x8F61 and len(data) == 24 + length and 0 < length <= 128 * 1024
    value = source ^ fmt
    for byte in data[24:]:
        value = ((value ^ byte) * 1099511628211) & 0xffffffffffffffff
    assert value == checksum, slot

storage = Path('runtime/system/Mupen64plus/shaders')
fixed = {'de488181': 11, '61f5cdd8': 18, '4f70bd4b': 22, 'fd323837': 26}
games = [shlex.split(line)[1] for line in Path('GAMES/copy-games.sh').read_text().splitlines()
         if line.strip().startswith('copy ') and "'n64/" in line]
assert len(list(storage.glob('*.keys'))) == len(games)
assert (storage / 'GLideN64.2c3c5317.GLES.keys').is_file()  # EXCITEBIKE64
for path in storage.glob('*.keys'):
    version, count, *keys = [int(v, 16) for v in path.read_text().splitlines()]
    assert version == 5 and count == len(keys) == len(set(keys)) and count > 0
    title = path.name.split('.')[1]
    binary = path.with_suffix('.shaders')
    if title not in fixed:
        assert not binary.exists()
        continue
    assert count == fixed[title]
    data = binary.read_bytes()
    version, options, length = struct.unpack_from('<III', data)
    assert (version, options, data[12:12+length]) == (59, 0x2802, b'Mali-G31')
    offset = 12 + length
    offset += 4 + struct.unpack_from('<I', data, offset)[0]
    assert struct.unpack_from('<I', data, offset)[0] == count
    offset += 4
    seen = []
    for _ in keys:
        key, inputs, fmt, length = struct.unpack_from('<QIII', data, offset)
        assert fmt and length
        seen.append(key)
        offset += 20 + length
    assert len(data) == offset and sorted(seen) == sorted(keys)
assert {f.name.split('.')[1] for f in storage.glob('*.shaders')} == set(fixed)
print(f'PASS 43 Flycast binary checksums and {len(games)} fixed N64 sets including {len(fixed)} Mali caches')

with tempfile.TemporaryDirectory() as work:
    root = Path(work)
    cache = root / 'flycast-lite/shader-pool'
    cache.mkdir(parents=True)
    (root / 'cores').mkdir()
    (root / 'roms').mkdir()
    (root / 'cores/mupen64plus_next_libretro.so').touch()
    (cache.parent / 'flycast_libretro.so').touch()
    (cache.parent / 'lite.cfg').touch()
    frontend = root / 'retroarch'
    frontend.write_text('#!/bin/sh\necho "$RUNOUT_PRECOMPILE|$RUNOUT_N64_GAME"\nprintf "%s\\n" "$@"\n')
    frontend.chmod(0o755)

    binaries = ('crusnwrld.z64', 'crusnext.z64', 'mk64.z64', 'rr64.z64')
    assert set(binaries) <= set(games)

    def generation(game, mode='native', core='mupen64plus_next'):
        (root / 'roms' / game).touch()
        output = sp.check_output(['sh', 'SYSTEM/sdl/run.sh', core, mode, game],
                                 env=dict(os.environ, TEST_ROOT=work, RUNOUT_PRECOMPILE='inherited',
                                          RUNOUT_N64_GAME='inherited'),
                                 text=True, stderr=sp.PIPE)
        flags, *args = output.splitlines()
        precompile, profile = flags.split('|')
        if core == 'mupen64plus_next':
            assert profile == game
            assert precompile == ('' if game in binaries else '1')
            cfg = Path(args[args.index('--appendconfig') + 1])
            assert cfg == root / 'openroad.cfg'
            lines = cfg.read_text().splitlines()
            assert 'audio_latency = "96"' in lines and 'config_save_on_exit = "false"' in lines
            if mode != 'native':
                width, height = (640, 512) if mode == 'low' else (800, 640)
                assert f'video_fullscreen_x = "{width}"' in lines
                assert f'video_fullscreen_y = "{height}"' in lines
            else:
                assert not any(s.startswith('video_fullscreen_') for s in lines)
        else:
            assert not precompile and not profile
            assert 'audio_latency' not in Path(args[args.index('--appendconfig') + 1]).read_text()

    for game in games + ['unknown.z64', 'User Game.n64', 'User Game.v64']:
        generation(game)
    for game in ('crusnwrld.z64', 'Excitebike 64.z64'):
        for mode in ('low', 'mid'):
            generation(game, mode)
    for game in ('td6.chd', 'unknown.chd', 'crusnwrld.chd', 'sonicr.cdi', 'f355.chd', 'crazytaxi.chd', 'crzytaxi.zip'):
        generation(game, core='flycast-lite')
print('PASS fixed shader startup, shared N64 audio settings and display modes')
