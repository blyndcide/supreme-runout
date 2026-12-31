"""Exercise the shipped wheel transform without requiring a cabinet."""
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile

cfg = Path('SYSTEM/retroarch.cfg').read_text()
for key, value in [('steering_center_gain', .60), ('steering_deadzone', .02),
                   ('analog_response_curve', 1), ('analog_deadzone', 0),
                   ('analog_sensitivity', 1)]:
    assert [float(v) for v in re.findall(r'^input_' + key + r' = "(.*?)"$', cfg, re.M)] == [value], key

for path in Path('SYSTEM/config').glob('*/*.opt'):
    for line in path.read_text().splitlines():
        if 'deadzone =' in line:
            assert float(line.split('"')[1].rstrip('%')) == 0, path

# Compile the exact helper added to the pinned RetroArch source.
patch = Path('patches/retroarch.patch').read_text()
assert patch.count('= runout_axis(pad->ident,') == 2  # open and event
helper = re.search(r'^\+static int16_t runout_axis\(.*?^\+\}$', patch, re.M | re.S).group()
source = r"""
#include <assert.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <linux/input.h>
typedef struct {
    struct { float input_steering_center_gain, input_steering_deadzone; } floats;
} settings_t;
static settings_t cfg = {{0.60f, 0.02f}};
static settings_t *config_get_ptr(void) { return &cfg; }
""" + re.sub(r'^\+', '', helper, flags=re.M) + r"""
#define WHEEL(v) runout_axis("bte_controller", ABS_X, (v))
int main(void) {
    assert(WHEEL(655) == 0 && WHEEL(657) > 0);
    assert(abs(WHEEL(3277) - 1773) <= 1);
    assert(abs(WHEEL(16384) - 14379) <= 1);
    assert(WHEEL(32767) == 32767);
    int previous = 0;
    for (int i = 0; i <= 32767; ++i) {
        int v = WHEEL(i);
        assert(v >= previous && v <= i && WHEEL(-i) == -v);
        previous = v;
        assert(runout_axis("bte_controller", ABS_Z, i) == i);
        assert(runout_axis("bte_controller", ABS_RZ, -i) == -i);
        assert(runout_axis("gamepad", ABS_X, i) == i);
    }
    cfg.floats.input_steering_center_gain = 1;
    cfg.floats.input_steering_deadzone = 0;
    for (int i = -32767; i <= 32767; ++i)
        assert(WHEEL(i) == i);
}
"""
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / 'wheel'
    subprocess.run(['cc', '-O2', '-x', 'c', '-', '-o', exe], input=source, text=True, check=True)
    subprocess.run([exe], check=True)
print('PASS wheel response, deadzone, full lock, pedal and controller isolation')

# Exercise the conversion shipped in the FBNeo source archive. Big Run
# converts its wheel to 0..255 and its accelerator with INPUT_LINEAR.
with tarfile.open('sources/fbneo.tar.gz') as archive:
    def read(name):
        return archive.extractfile('fbneo/src/' + name).read().decode().replace('\r', '')
    joy = read('burn/devices/joyprocess.cpp')
    defs = read('burn/devices/joyprocess.h')
    konami = read('burn/drv/konami/d_wecleman.cpp')
    steering = re.search(r'^static UINT8 steer_nice\(\).*?^\}', konami, re.M | re.S).group()
    frontend = read('burner/libretro/libretro.cpp')
    preset_list = frontend.split('static bool runout_driving_game(')[1].split('};')[0]
    assert '"hotchase"' in preset_list and '"wecleman"' not in preset_list
    remaps = Path('GAMES/ControlRemaps/FinalBurn Neo')
    template = remaps / 'FinalBurn Neo.rmp'
    assert template.is_file() and '"FinalBurn Neo"' not in preset_list
    for file in set(remaps.glob('*.rmp')) - {template}:
        assert f'"{file.stem}"' in preset_list, file

source = r"""
#include <cassert>
#include <cstdlib>
#include <cstdint>
#define __LIBRETRO__
using UINT8 = uint8_t; using INT16 = int16_t; using UINT16 = uint16_t;
using INT32 = int32_t; using UINT32 = uint32_t;
bool runout_wheel;
""" + '\n'.join(line for line in defs.splitlines()
                 if line.startswith(('#define INPUT_', 'UINT8 ProcessAnalog('))) + '\n'
source += joy[joy.index('UINT32 scalerange('):]
source += '\nstatic INT16 Analog0; static int game_select;\n' + steering + r"""
int main() {
    int last = -1;
    for (int x = -1023; x <= 1023; ++x) {
        const int pedal = INPUT_DEADZONE | INPUT_LINEAR | INPUT_MIGHTBEDIGITAL;
        runout_wheel = false;
        int stock = ProcessAnalog(x, 0, pedal, 0, 255);
        runout_wheel = true;
        assert(ProcessAnalog(x, 0, pedal, 0, 255) == stock);
        int v = ProcessAnalog(x, 0, INPUT_DEADZONE, 0, 255);
        assert(v == ProcessAnalog(-x, 1, INPUT_DEADZONE, 0, 255));
        assert(v >= last && (x != -1023 || v == 0));
        if (x == 0) assert(v == 128);
        if (abs(x) >= 5) assert(v != 128);
        last = v;
    }
    assert(last == 255);

    // Hot Chase ignores offsets 1..4 and reaches full turn at 16.
    // Exercise the actual steering port, not just the generic converter.
    game_select = 1;
    Analog0 = 0;
    assert(steer_nice() == 128);
    int previous = 4;
    for (int x = 1; x <= 1023; ++x) {
        Analog0 = x;
        int step = steer_nice() - 128;
        assert(step >= 5 && step <= 16);
        assert(step == previous || step == previous + 1);
        if (x <= 900) assert(step < 16);
        Analog0 = -x;
        assert(steer_nice() == 128 - step);
        previous = step;
    }
    assert(previous == 16);
    Analog0 = 32767;
    assert(steer_nice() == 144);
    Analog0 = -32768;
    assert(steer_nice() == 112);
    // WEC Le Mans is outside the cabinet preset list. Both games should
    // still use the same original lookup table outside the cabinet mode.
    runout_wheel = false;
    for (Analog0 = -1023; Analog0 <= 1023; ++Analog0) {
        game_select = 0;
        int other = steer_nice();
        game_select = 1;
        assert(steer_nice() == other);
    }
}
"""
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / 'fbneo-wheel'
    subprocess.run(['c++', '-O2', '-x', 'c++', '-', '-o', exe], input=source, text=True, check=True)
    subprocess.run([exe], check=True)
print('PASS FBNeo steering range, reversed wheel and unchanged accelerator')
print('PASS Hot Chase steering steps, neutral, full lock and shared driver isolation')

# Run the shipped MAME dial conversion for one player and port.
with tarfile.open('sources/mame2003.tar.gz') as archive:
    inputs = archive.extractfile('mame2003/src/inptport.c').read().decode('latin1')
start = inputs.index('static int dial_accum[')
end = inputs.index('\n\t}', start)
source = r"""
#include <assert.h>
#include <string.h>
enum { MAX_INPUT_PORTS = 1, port = 0, player = 0, axis = 0 };
struct driver { const char *name; };
struct machine { struct driver *gamedrv; };
static int step(const char *game, int value) {
    struct driver d = {game};
    struct machine m = {&d}, *Machine = &m;
    int analog_current_axis[1][1] = {{value}};
    int delta = 0;
""" + inputs[start:end] + r"""
    return delta;
}
int main(void) {
    const char *games[] = {"polepos", "polepos2", "offroad", "csprint"};
    for (int i = 0; i < 4; ++i) {
        const char *game = games[i];
        for (int x = -128; x <= 128; ++x) {
            int total = 0;
            for (int frame = 0; frame < 128; ++frame)
                total += step(game, x);
            assert(total == x * (i < 2 ? 3 : 7));
            assert(step(game, 16) == 0);
            assert(step(game, 0) == 0);
        }
    }
}
"""
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / 'mame-dial'
    subprocess.run(['cc', '-O2', '-x', 'c', '-', '-o', exe], input=source, text=True, check=True)
    subprocess.run([exe], check=True)
print('PASS Pole Position I and II dial sensitivity, centering and other dial games')
