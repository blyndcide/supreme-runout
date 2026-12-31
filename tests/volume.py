"""Feed the volume listener synthetic evdev capabilities without opening any devices."""
from pathlib import Path
import subprocess as sp
import tempfile

source = Path('src/volkeys.c').read_text()
check = source[source.index('static int volume_input('):source.index('int main(')]
fixture = r'''
#include <assert.h>
#include <limits.h>
#include <linux/input.h>
#include <string.h>
static unsigned char simulated[KEY_MAX / 8 + 1];
static int result;
static int fake_query(int fd, unsigned long request, void *bits) {
    assert(fd == 12 && request == EVIOCGBIT(EV_KEY, sizeof simulated));
    memcpy(bits, simulated, sizeof simulated);
    return result;
}
#define ioctl fake_query
'''
cases = r'''
int main(void) {
    result = -1;
    assert(volume_input(12));
    result = 1;
    assert(volume_input(12));
    result = sizeof simulated;
    assert(!volume_input(12));
    simulated[BTN_START / 8] |= 1u << (BTN_START % 8);
    assert(!volume_input(12));
    for (int code = KEY_MUTE; code <= KEY_VOLUMEUP; ++code) {
        simulated[code / 8] = 1u << (code % 8);
        assert(volume_input(12));
        memset(simulated, 0, sizeof simulated);
    }
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/'volume'
    sp.run(['cc', '-Wall', '-Wextra', '-O2', '-x', 'c', '-', '-o', exe],
           input=fixture+check+cases, text=True, check=True)
    sp.run([exe], check=True)
print('PASS volume keys, mixed devices, wheel-only input and unavailable capabilities')
