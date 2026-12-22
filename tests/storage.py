"""Exercise cabinet storage decisions with fake mount tables and shell builtins only."""
from pathlib import Path
import re
import shlex
import subprocess as sp
import tempfile
import os

hook = Path('SYSTEM/sdcard_update.sh').read_text()
shell = shlex.split(os.environ.get('TEST_CABINET_SHELL', '/bin/sh'))
assert hook.startswith('#!/bin/busybox ash\n')
assert '/bin/sh ./start.sh &' in hook
guard = hook[hook.index('check_card()'):hook.index('# Only compact images')]
assert guard.strip().endswith('check_card || exit 1')
assert hook.index('check_card || exit 1') < hook.index('/mnt/first-boot')
assert hook.index('\ndocs_suspend\n') < hook.index('. /mnt/sdl/frontend.sh') < hook.index('\ndocs_finish\n') < hook.index('./start.sh')
guard = guard.replace('/sys/class/block/mmcblk0/device/type', 'card-type').replace('/proc/mounts', 'mounts')

root = '/dev/ubi0_4 / ubifs ro,noatime,nodiratime 0 0\n'
stock = '/dev/ubi0_5 /game/docs ubifs rw,noatime,nodiratime 0 0\n'
system = '/dev/mmcblk0p5 /mnt ext4 rw,relatime 0 0\n'
docs = hook[hook.index('docs_parked=0'):hook.index('\ndocs_suspend\n')]
docs = docs.replace('/proc/mounts', 'mounts').replace('! -c /dev/ubi0_5', '! -f device')
docs = docs.replace('-d /game/docs', '-d docs').replace('-L /game/docs', '-L docs')
fixture = r'''
sync() { :; }
sleep() { :; }
umount() {
    [ "$*" = /game/docs ] || exit 9
    echo unmount
    [ "$mode" != busy ] || return 1
    printf '%s' "$root" >mounts
}
mount() {
    [ "$*" = "-t ubifs -o rw,noatime,nodiratime /dev/ubi0_5 /game/docs" ] || exit 9
    echo restore
    case "$mode" in
        failed) return 1;;
        false_success) return 0;;
        retry) mode=ok; return 1;;
    esac
    printf '%s' "$stock" >>mounts
}
docs_suspend
case "$mode" in
    interrupted) exit 7;;
    replaced) echo '/dev/other /game/docs ext4 rw 0 0' >>mounts;;
esac
docs_finish
echo handoff
'''

with tempfile.TemporaryDirectory() as folder:
    work = Path(folder)
    (work/'docs').mkdir()

    def run(script, mounts, mode='ok'):
        (work/'mounts').write_text(mounts)
        return sp.run([*shell, '-c', 'PATH=/nonexistent\n' + script], cwd=work, text=True,
                      env=dict(os.environ, root=root, stock=stock, mode=mode),
                      capture_output=True, timeout=5)

    for kind, mounts, allowed in [
            ('SD', root+stock+system, True), ('SD', system, True),
            ('MMC', system, False), ('unknown', system, False),
            ('SD', root, False), ('SD', system+system, False),
            ('SD', system.replace('mmcblk0p5', 'mmcblk0p1'), False),
            ('SD', system.replace('ext4', 'ubifs'), False),
            ('SD', system+'/dev/other /mnt/roms ext4 rw 0 0\n', False)]:
        (work/'card-type').write_text(kind+'\n')
        result = run(guard, mounts)
        assert result.returncode == (0 if allowed else 1), (kind, mounts, result)
    (work/'card-type').unlink()
    assert run(guard, system).returncode != 0

    def check(mounts, mode, actions, rc=0):
        result = run(docs+fixture, mounts, mode)
        assert result.returncode == rc and result.stdout.split() == actions.split(), (mode, result)
        if rc == 0 or mode == 'interrupted':
            assert (work/'mounts').read_text() == mounts

    check(root+stock, 'missing_device', 'handoff')
    (work/'device').touch()
    for layout in [root, stock, root+stock*2, root+stock.replace('rw,', 'ro,'),
                   root.replace('ro,', 'rw,')+stock, root+stock+stock.replace('/game/docs', '/alias'),
                   root+stock+'tmpfs /game/docs/sub tmpfs rw 0 0\n']:
        check(layout, 'unexpected', 'handoff')
    check(root+stock, 'busy', 'unmount handoff')
    check(root+stock, 'ok', 'unmount restore handoff')
    check(root+stock, 'retry', 'unmount restore restore handoff')
    check(root+stock, 'interrupted', 'unmount restore', 7)
    check(root+stock, 'replaced', 'unmount', 1)
    for mode in ('failed', 'false_success'):
        result = run(docs+fixture, root+stock, mode)
        assert result.returncode == 1 and 'restore' in result.stdout and 'handoff' not in result.stdout

# Flag new internal device references outside the reviewed mount and stock entry code.
other = hook.replace(hook[hook.index('docs_parked=0'):hook.index('\ndocs_suspend\n')], '')
for script in [other, *(p.read_text() for p in Path('SYSTEM/sdl').glob('*.sh')),
               *(p.read_text() for p in Path('src').glob('*') if p.is_file())]:
    assert not re.search(r'/dev/(?:ubi|mtd|nand|mmcblk[1-9])|/game/docs', script)
for cfg in [Path('SYSTEM/retroarch.cfg'), Path('SYSTEM/flycast-lite/lite.cfg')]:
    text = cfg.read_text()
    for key in ('savefile_directory', 'savestate_directory', 'system_directory'):
        paths = re.findall(rf'^{key} = "([^"]+)"$', text, re.M)
        assert len(paths)==1 and paths[0].startswith((':/', '/mnt/')) and '..' not in Path(paths[0]).parts
print('PASS SD identity, stock volume guards, interrupted exit, restore verification and save paths')
