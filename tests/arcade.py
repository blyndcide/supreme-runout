"""Verify the cabinet presets, release binaries and their source distributions."""
from pathlib import Path
import re
import struct
import tarfile

psp = Path('runtime/cores/ppsspp_libretro.so').read_bytes()
tables = set(re.findall(rb'vfpu/(vfpu_[a-z0-9_]+\.dat)', psp))
shipped = {f.name.encode() for f in Path('runtime/system/PPSSPP/vfpu').glob('*.dat') if f.stat().st_size}
assert tables and tables == shipped
print('PASS PPSSPP math tables match the ARM core')

# PPSSPP v1.17.1 saves shader IDs, followed by vertex/fragment pairs.
# Reject incomplete lists, extra data and caches for a desktop GPU.
name = 'ULUS10025.glshadercache'
assert name.encode() in psp and b'v1.17.1' in psp
seed = (Path('runtime/system/PPSSPP') / name).read_bytes()
magic, version, flags, depth, nv, nf, pairs = struct.unpack_from('<7I', seed)
assert (magic, version, flags, depth) == (0x83277592, 36, 0x11ac98, 0)
assert (nv, nf, pairs) == (13, 34, 48)
assert len(seed) == 28 + 8 * (nv + nf + 2 * pairs)
vs = set(struct.unpack_from(f'<{nv}Q', seed, 28))
fs = set(struct.unpack_from(f'<{nf}Q', seed, 28 + 8 * nv))
linked = set(struct.iter_unpack('<QQ', seed[28 + 8 * (nv + nf):]))
assert (len(vs), len(fs), len(linked)) == (nv, nf, pairs)
assert {v for v, f in linked} == vs and {f for v, f in linked} == fs
print('PASS Burnout Legends shader IDs and 48 linked programs')

config = Path('SYSTEM/config')
fbneo = config / 'FinalBurn Neo'
defaults = (fbneo / 'FinalBurn Neo.opt').read_text().splitlines()
assert 'fbneo-frameskip-type = "Manual"' in defaults
assert 'fbneo-frameskip-manual-threshold = "33"' in defaults
assert 'fbneo-allow-depth-32 = "disabled"' in defaults
for preset in fbneo.glob('*.opt'):
    options = preset.read_text().splitlines()
    for game in ('f1en', 'slipstrmh', 'radr', 'orunners'):
        assert f'fbneo-dipswitch-{game}-Steering_Response = "Linear"' in options, (game, preset)
print('PASS FBNeo audio feedback, 16-bit rendering and linear System 32 wheel presets')

for game in ('radr', 'orunners', 'dblaxle', 'superchs'):
    fb = game in ('radr', 'orunners')
    base = config / ('FinalBurn Neo' if fb else 'MAME 2003 (0.78)') / game
    assert 'audio_latency = "96"' in (Path('GAMES/GameOverrides') / base.parent.name / (game + '.cfg')).read_text().splitlines()
    opts = base.with_suffix('.opt').read_text().splitlines()
    required = ['fbneo-allow-depth-32 = "disabled"', 'fbneo-fixed-frameskip = "1"',
                'fbneo-frameskip-type = "Fixed"'] if fb else [
                'mame2003_frameskip = "auto"', 'mame2003_sample_rate = "30000"']
    for setting in required:
        assert setting in opts, (game, setting)

settings = Path('SYSTEM/retroarch.cfg').read_text().splitlines()
assert 'input_remapping_directory = ":/roms/ControlRemaps"' in settings
assert 'auto_remaps_enable = "true"' in settings and 'remap_save_on_exit = "true"' in settings
mounts = Path('SYSTEM/sdcard_update.sh').read_text()
assert 'rw,noatime,sync,nosuid,nodev,noexec,utf8 /dev/mmcblk0p1 /mnt/roms' in mounts
assert 'ro,nosuid,nodev,noexec /dev/mmcblk0p1 /mnt/roms' in mounts
assert not Path('SYSTEM/remaps').exists()
n64 = config / 'Mupen64Plus-Next'
defaults = (n64 / 'Mupen64Plus-Next.opt').read_text().splitlines()
assert 'mupen64plus-alt-map = "True"' in defaults
# California Speed needs accurate coordinates for the title and race timer.
key = 'mupen64plus-EnableInaccurateTextureCoordinates'
assert f'{key} = "True"' in defaults
assert f'{key} = "False"' in (n64 / 'calspeed.opt').read_text().splitlines()
# With fragment depth writes disabled, distant mountains hide the first bend.
key = 'mupen64plus-EnableFragmentDepthWrite'
off, on = f'{key} = "False"', f'{key} = "True"'
assert defaults.count(off) == 1
south_park = (n64 / 'South Park Rally.opt').read_text().splitlines()
assert south_park == [on if line == off else line for line in defaults]
print('PASS South Park Rally N64 enables fragment depth writes and keeps other defaults')
taxi = Path('GAMES/ControlRemaps/FlycastLite/crazytaxi.rmp').read_text().splitlines()
# Flycast maps RetroPad A (8) to Dreamcast B (Drive), B (0) to A (Reverse).
# Red sends R3 for controller C. Right orange confirms, left and Music browse.
for button, target in [('x', 15), ('up', 8), ('down', 0), ('a', 0), ('b', 18), ('y', 19)]:
    assert f'input_player1_btn_{button} = "{target}"' in taxi, button
assert 'input_libretro_device_p3 = "1"' in taxi and 'input_remap_port_p3 = "2"' in taxi
sonic = Path('GAMES/ControlRemaps/FlycastLite/sonicr.rmp').read_text().splitlines()
for button, target in [('r2', 8), ('x', 0), ('l2', -1), ('b', 12), ('a', 13), ('l', 12), ('r', 13)]:
    assert f'input_player1_btn_{button} = "{target}"' in sonic, button
override = Path('GAMES/GameOverrides/FlycastLite/sonicr.cfg').read_text().splitlines()
assert {'input_player1_l_axis = "+2"', 'input_player1_r_axis = "+2"'} <= set(override)
assert all(f.stem == f.parent.name for f in config.glob('*/*.cfg'))
for key in ('log_to_file', 'log_verbosity'):
    assert [line for line in settings if line.startswith(key + ' =')] == [key + ' = "false"']
for file in ('SYSTEM/sdcard_update.sh', 'SYSTEM/sdl/frontend.sh', 'runtime/sdl/demo', 'runtime/sdl/menu', 'runtime/volkeys'):
    data = Path(file).read_bytes()
    for marker in (b'attract-test.log', b'enable-debug', b'retroarch.log', b'Game exit:', b'watcher ready',
                   b'watcher stopped:', b'elapsed_ms=', b'volkeys: watching', b'Post-run CPU'):
        assert marker not in data, (file, marker)
for name, folder, notice in [('fbneo', 'cores', 'src/license.txt'),
                             ('mame2003', 'cores', 'LICENSE.md'),
                             ('mupen64plus_next', 'cores', 'LICENSE'),
                             ('flycast', 'flycast-lite', 'LICENSE')]:
    core = (Path('runtime') / folder / (name + '_libretro.so')).read_bytes()
    assert core[:6] == b'\x7fELF\x01\x01' and core[18:20] == b'\x28\x00', name
    if name == 'mupen64plus_next':
        assert b'RUNOUT_N64_GAME' in core
    for marker in (b'pacing.csv', b'-frames.csv', b'RUNOUT_TEST', b'TAXI_BENCH', b'sprite_wait_us', b'shortwrites,buffer_reports',
                   b'DCM t_ms=', b'LITE build=', b'/mnt/system/dblaxle'):
        assert marker not in core, (name, marker)
    with tarfile.open('sources/' + name + '.tar.gz') as archive:
        license_file = Path('runtime/licenses') / {'flycast': folder, 'mupen64plus_next': 'mupen64plus'}.get(name, name)
        license_data = archive.extractfile(name + '/' + notice)
        assert license_data and license_data.read() == license_file.with_suffix('.txt').read_bytes()
        for line in Path('patches/' + name + '.patch').read_bytes().splitlines():
            if line.startswith(b'+++ b/'):
                assert archive.getmember(name + '/' + line[6:].decode()).isfile()
print('PASS arcade presets, ARM release cores, logging disabled, sources and license files')
