"""Exercise the selector policy, real supervisor and shell handoff without a cabinet."""
import os
from pathlib import Path
import shlex
import subprocess as sp
import tempfile
import time

root = Path.cwd()
shell = shlex.split(os.environ.get('TEST_CABINET_SHELL', '/bin/sh'))
with tempfile.TemporaryDirectory() as folder:
    work = Path(folder)

    def compile_test(name, source, cpp=False):
        compiler = os.environ.get('CXX', 'c++') if cpp else os.environ.get('CC', 'cc')
        sp.run([*shlex.split(compiler), '-I', str(root/'src'), '-std=c++17' if cpp else '-std=gnu11',
                '-Wall', '-Wextra', '-x', 'c++' if cpp else 'c', '-', '-o', name],
               input=source, text=True, cwd=work, check=True)

    compile_test('policy', r'''
#include "demo.hpp"
#include <cassert>
#include <vector>
struct Game { std::string rom; };
int main() {
    using namespace demo;
    assert(!due(false, 600000, 0));
    assert(!due(true, 59999, 0) && due(true, 60000, 0));
    assert(!due(true, 60001, 59999));
    uint32_t beforeWrap = UINT32_MAX - 100;
    assert(due(true, beforeWrap + 60000, beforeWrap));
    assert(save(true, "toggle") && !access("toggle", F_OK));
    assert(save(false, "toggle") && access("toggle", F_OK));
    assert(!save(true, "missing/toggle"));
    std::vector<Game> games{{""}, {""}};
    assert(choose(games, "", 1) == -1);
    games.push_back({"solo"});
    assert(choose(games, "solo", 1) == 2);
    games.push_back({"another"});
    games.push_back({"last"});
    int seen = 0;
    for (unsigned i=1; i<200; ++i) {
        int pick = choose(games, "solo", i*1000003);
        assert(pick == 3 || pick == 4);
        seen |= 1 << pick;
    }
    assert(seen == 24);
}
''', cpp=True)
    sp.run(['./policy'], cwd=work, check=True)

    compile_test('demo', r'''
#define main production_main
#include "demo.c"
#undef main
#include <assert.h>
#include <stdlib.h>
int main(int argc, char **argv) {
    assert(argc==2 && GAME_MS==600000);
    struct axis axes[ABS_CNT] = {{0}};
    axes[ABS_X] = (struct axis){128, 10};
    axes[ABS_Z] = axes[ABS_RZ] = (struct axis){-32768, 2700};
    struct input_event e = {.type=EV_ABS, .code=ABS_X, .value=132};
    assert(!activity(&e, axes, 5));
    e.value = 118; assert(activity(&e, axes, 5));
    e.code = ABS_Z; e.value = -30000; assert(activity(&e, axes, 5));
    e.code = ABS_RZ; assert(activity(&e, axes, 5));
    // Real cabinet trace: a gear report arrived 5 ms after the watcher opened.
    e.code = ABS_HAT0X;
    for (int rest=-1; rest<=1; ++rest) {
        e.value = rest;
        assert(!activity(&e, axes, 5));
        e.value = rest ? 0 : 1;
        assert(!activity(&e, axes, 1999));
        assert(!activity(&e, axes, 2000));
        e.value = rest;
        assert(activity(&e, axes, 2000));
    }
    e.type = EV_KEY; e.code = BTN_START; e.value = 1; assert(activity(&e, axes, 5));
    const int audio[] = {KEY_VOLUMEUP, KEY_VOLUMEDOWN, KEY_MUTE};
    for (unsigned i=0; i<sizeof(audio)/sizeof(audio[0]); ++i)
        for (int value=0; value<=2; ++value) {
            struct input_event key = {.type=EV_KEY, .code=audio[i], .value=value};
            assert(!activity(&key, axes, 5000));
        }
    char path[64];
    snprintf(path, sizeof(path), "/proc/%s/stat", argv[1]);
    int statfd=open(path,O_RDONLY);
    if (statfd<0) return 0;
    int p[2];
    assert(pipe(p)==0);
    struct pollfd fd = {.fd=p[0], .events=POLLIN};
    const char *mode=getenv("EVENT");
    if (!strcmp(mode,"volume") || !strcmp(mode,"volume-start")) {
        struct input_event keys[] = {{.type=EV_KEY, .code=KEY_VOLUMEUP, .value=1}, e};
        size_t size = !strcmp(mode,"volume") ? sizeof(keys[0]) : sizeof(keys);
        assert(write(p[1],keys,size)==(ssize_t)size);
    }
    if (!strcmp(mode,"input")) assert(write(p[1],&e,sizeof(e))==sizeof(e));
    if (!strcmp(mode,"gear-init")) {
        e.type=EV_ABS; e.code=ABS_HAT0X; e.value=1;
        assert(write(p[1],&e,sizeof(e))==sizeof(e));
    }
    if (!strcmp(mode,"lost")) close(p[1]);
    if (!strcmp(mode,"noise")) {
        e.type=EV_ABS; e.code=ABS_X; e.value=129;
        assert(write(p[1],&e,sizeof(e))==sizeof(e));
    }
    int duration=!strcmp(mode,"timeout") ? 250 : 0;
    return watch(statfd,&fd,1,axes,duration);
}
''')
    for mode, code in [('expire', 11), ('noise', 11), ('gear-init', 11), ('input', 0), ('lost', 0),
                       ('volume', 11), ('volume-start', 0)]:
        result = sp.run(['./demo', str(os.getpid())], cwd=work, timeout=3, env=dict(os.environ, EVENT=mode))
        assert result.returncode == code, (mode, result)
    # A game that already exited (including a zombie) never requests a rotation.
    with sp.Popen(['true']) as game:
        os.waitid(os.P_PID, game.pid, os.WEXITED | os.WNOWAIT)
        for reaped in (False, True):
            if reaped:
                game.wait()
            sp.run(['./demo', str(game.pid)], cwd=work, env=dict(os.environ, EVENT='expire'), check=True)

    rom = "n64/Demo's Race/race.z64"
    (work/'roms'/rom).parent.mkdir(parents=True)
    (work/'roms'/rom).touch()
    (work/'cores').mkdir()
    (work/'cores/mupen64plus_next_libretro.so').touch()
    (work/'run.sh').write_bytes(Path('SYSTEM/sdl/run.sh').read_bytes())
    (work/'retroarch').write_text('#!/bin/sh\necho $$\nfor arg do echo "$arg"; done\nexit 11\n')
    (work/'retroarch').chmod(0o755)
    for core in ('mupen64plus_next', 'retroarch'):
        with sp.Popen(['sh', './run.sh', core, 'native', rom], cwd=work,
                      env=dict(os.environ, TEST_ROOT=folder), stdout=sp.PIPE, text=True) as game:
            args = game.communicate(timeout=3)[0].splitlines()
            assert game.returncode == 11 and int(args[0]) == game.pid
            if core == 'retroarch':
                assert args[1:] == ['--config', str(work/'retroarch.cfg')]
            else:
                assert args[-1] == str(work/'roms'/rom)

    # Exercise the real frontend, launcher and watcher with a simulated game.
    # A claimed session blocks until explicitly released.
    boot = Path('SYSTEM/sdcard_update.sh').read_text()
    hook = boot[boot.index('if [ -x /mnt/sdl/menu'):boot.index('# END Supreme Runout')]
    assert '. /mnt/sdl/frontend.sh' in hook
    hook = hook.replace('/mnt/sdl/', './').replace('/mnt/retroarch', './retroarch')
    hook = 'fbset(){ :; }; sync(){ :; }\n' + hook + 'echo "$$ $?" >cleanup\n'
    frontend = Path('SYSTEM/sdl/frontend.sh').read_text().replace('cd /mnt/sdl', 'cd .')
    frontend = frontend.replace('unset TEST_ROOT', 'export TEST_ROOT="$PWD"')
    frontend = frontend.replace('/run/openroad-launch', './launch')
    (work/'frontend.sh').write_text(frontend)
    (work/'menu').write_text('''#!/bin/sh
echo "${1:-idle}" >>calls
[ "$(wc -l <calls)" = 1 ] && exit 11
exit 10
''')
    (work/'menu').chmod(0o755)
    (work/'retroarch').write_text('''#!/bin/sh
trap 'echo timeout >>events; exit "$GAME_EXIT"' TERM
echo "$$" >pid
for arg do echo "$arg" >>args; done
case "$EVENT" in
 timeout) while :; do sleep 0.02; done;;
 input|lost) while [ ! -e release ]; do sleep 0.02; done;;
esac
exit "$GAME_EXIT"
''')
    for launch, event, code, rotate in [
            ('demo', 'input', 0, False), ('demo', 'lost', 0, False),
            ('demo', 'timeout', 0, True), ('demo', 'timeout', 1, False),
            ('play', 'manual', 11, False), ('play', 'manual', 10, False)]:
        for name in ('calls', 'pid', 'args', 'release', 'events', 'cleanup'):
            (work/name).unlink(missing_ok=True)
        (work/'launch').write_text(f'{launch}|mupen64plus_next|native|{rom}\n')
        with sp.Popen([*shell, '-c', hook], cwd=work,
                      env=dict(os.environ, EVENT=event, GAME_EXIT=str(code)), stderr=sp.PIPE, text=True) as front:
            try:
                if event in ('input', 'lost'):
                    for _ in range(150):
                        if (work/'pid').exists() and (work/'pid').read_text().strip():
                            pid = int((work/'pid').read_text())
                            children = Path(f'/proc/{front.pid}/task/{front.pid}/children').read_text()
                            if children.split() == [str(pid)]:
                                break
                        time.sleep(.01)
                    else:
                        raise AssertionError('watcher or launch shell still present')
                    assert (work/'calls').read_text().splitlines() == ['idle']
                    assert not (work/'events').exists()
                    (work/'release').touch()
                _, err = front.communicate(timeout=3)
                assert front.returncode == 0 and not err, err
                assert (work/'cleanup').read_text().strip() == f'{front.pid} 0'
            finally:
                (work/'release').touch()
                if front.poll() is None:
                    front.kill()
        assert (work/'calls').read_text().splitlines() == ['idle', '--rotate' if rotate else 'idle']
        assert (work/'args').read_text().splitlines()[-1] == str(work/'roms'/rom)
        assert (work/'events').exists() == (event == 'timeout')
print('PASS demo persistence, idle, picker, watcher exit on takeover, rotation and game return')
