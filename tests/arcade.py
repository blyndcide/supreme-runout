"""Verify the cabinet presets, release binaries and their source distributions."""
from pathlib import Path
import tarfile

config = Path('SYSTEM/config')
for game in ('radr', 'orunners', 'dblaxle'):
    fb = game != 'dblaxle'
    base = config / ('FinalBurn Neo' if fb else 'MAME 2003 (0.78)') / game
    assert 'audio_latency = "96"' in base.with_suffix('.cfg').read_text().splitlines()
    opts = base.with_suffix('.opt').read_text().splitlines()
    required = ['fbneo-allow-depth-32 = "disabled"', 'fbneo-fixed-frameskip = "1"',
                'fbneo-frameskip-type = "Fixed"'] if fb else [
                'mame2003_frameskip = "auto"', 'mame2003_sample_rate = "30000"']
    for setting in required:
        assert setting in opts, (game, setting)

settings = Path('SYSTEM/retroarch.cfg').read_text().splitlines()
for key in ('log_to_file', 'log_verbosity'):
    assert [line for line in settings if line.startswith(key + ' =')] == [key + ' = "false"']
for name, folder, notice in [('fbneo', 'cores', 'src/license.txt'),
                             ('mame2003', 'cores', 'LICENSE.md'),
                             ('flycast', 'flycast-lite', 'LICENSE')]:
    core = (Path('runtime') / folder / (name + '_libretro.so')).read_bytes()
    assert core[:6] == b'\x7fELF\x01\x01' and core[18:20] == b'\x28\x00', name
    for marker in (b'pacing.csv', b'RUNOUT_TEST', b'sprite_wait_us', b'shortwrites,buffer_reports',
                   b'DCM t_ms=', b'LITE build=', b'/mnt/system/dblaxle'):
        assert marker not in core, (name, marker)
    with tarfile.open('sources/' + name + '.tar.gz') as archive:
        license_file = Path('runtime/licenses') / (folder if name == 'flycast' else name)
        license_data = archive.extractfile(name + '/' + notice)
        assert license_data and license_data.read() == license_file.with_suffix('.txt').read_bytes()
        for line in Path('patches/' + name + '.patch').read_bytes().splitlines():
            if line.startswith(b'+++ b/'):
                assert archive.getmember(name + '/' + line[6:].decode()).isfile()
print('PASS arcade presets, ARM release cores, logging disabled, sources and license files')
