"""Exercise the shipped wheel transform without requiring a cabinet."""
from pathlib import Path
import re
import subprocess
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
