"""Test the packaged ARM frontend with a small synthetic cartridge and no real games."""
import os
from pathlib import Path
import resource
import shutil
import subprocess as sp
import tarfile
import tempfile

repo = Path(__file__).resolve().parents[1]
frontend = repo / 'runtime/retroarch'
lib = os.environ['LIBROOT']
compiler = os.environ.get('CROSS_COMPILE', 'arm-linux-gnueabihf-') + 'gcc'
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

with tempfile.TemporaryDirectory() as folder:
    work = Path(folder)
    base = dict(os.environ, HOME=folder, XDG_CACHE_HOME=folder, XDG_CONFIG_HOME=folder, TMPDIR=folder)
    for key in ('PROBE_REJECT', 'PROBE_RETAIN', 'RUNOUT_N64_GAME', 'LD_PRELOAD', 'LD_LIBRARY_PATH'):
        base.pop(key, None)
    with tarfile.open(repo / 'sources/mupen64plus_next.tar.gz') as archive:
        member = 'mupen64plus_next/libretro-common/include/libretro.h'
        (work / 'libretro.h').write_bytes(archive.extractfile(member).read())

    core = work / 'mupen64plus_next_libretro.so'
    sp.run([compiler, '-I', work, '-Wall', '-Wextra', '-Werror', '-O2', '-shared', '-fPIC',
            repo / 'tests/rom_lifetime.c', '-o', core], check=True)
    other = work / 'other_libretro.so'
    shutil.copyfile(core, other)
    run = [os.environ['QEMU_ARM'], '-L', lib, '-E', f'LD_LIBRARY_PATH={lib}/lib:{lib}/usr/lib',
           '-E', 'LD_BIND_NOW=1', frontend]

    def check(label, game='Racer.z64', *, launch='Racer.z64', retain=False, runahead=False,
              reject=False, library=core, persistent=False):
        cfg = work / 'test.cfg'
        cfg.write_text('load_dummy_on_core_shutdown = "false"\nvideo_driver = "null"\n'
                       'audio_driver = "null"\ninput_driver = "null"\ninput_joypad_driver = "null"\n'
                       'menu_driver = "rgui"\nconfig_save_on_exit = "false"\ncheevos_enable = "false"\n'
                       f'run_ahead_enabled = "{str(runahead).lower()}"\n')
        cart = work / game
        content = b'SR TEST' + bytes(65528) + bytes([91])
        cart.write_bytes(content)
        env = dict(base)
        if launch:
            env['RUNOUT_N64_GAME'] = launch
        if retain:
            env['PROBE_RETAIN'] = '1'
        if reject:
            env['PROBE_REJECT'] = '1'
        result = sp.run([*run, '--config', cfg, '-L', library, '--max-frames=5', cart],
                        stdout=sp.PIPE, stderr=sp.STDOUT, cwd=work, env=env, timeout=30)
        log = result.stdout.decode(errors='replace')
        assert f'TEST-LIFETIME {int(persistent)}' in log, label
        if reject:
            assert result.returncode in (1, 2), (label, result.returncode)
        else:
            assert result.returncode == 0 and 'TEST-UNLOADED' in log, (label, result.returncode)
        assert cart.read_bytes() == content

    check('default', launch=None, persistent=True)
    check('cabinet')
    check('custom title', 'Custom game.v64', launch='Custom game.v64')
    check('content switch', 'Other.n64', persistent=True)
    check('other core', library=other, persistent=True)
    check('core requests persistence', retain=True, persistent=True)
    check('user enables run-ahead', runahead=True, persistent=True)
    check('core rejects content', reject=True)
print('PASS ARM cartridge lifetime, explicit retention, core and game switches, rejection and unload')
