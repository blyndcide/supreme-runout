"""Exercise drawing and audio feedback in the packaged Mupen64Plus-Next core."""
import os
import shlex
import subprocess
import tarfile
import tempfile
from pathlib import Path

folder = Path('SYSTEM/config/Mupen64Plus-Next')
base = (folder/'Mupen64Plus-Next.opt').read_text()
for game, key, before, after in [('Polaris SnoCross', 'EnableLegacyBlending', 'True', 'False'),
                                  ('Top Gear Hyper Bike', 'EnableFBEmulation', 'False', 'True')]:
    original = f'mupen64plus-{key} = "{before}"'
    expected = base.replace(original, f'mupen64plus-{key} = "{after}"')
    assert expected != base and (folder/(game+'.opt')).read_text() == expected
print('PASS isolated snow and dirt track settings with shared N64 defaults')

with tarfile.open('sources/mupen64plus_next.tar.gz') as archive:
    core = archive.extractfile('mupen64plus_next/libretro/libretro.c').read().decode()
    gsp = archive.extractfile('mupen64plus_next/GLideN64/src/gSP.cpp').read().decode()
    rsp = archive.extractfile('mupen64plus_next/GLideN64/src/RSP.cpp').read().decode()
    assert '!RSP.infloop && !config.frameBufferEmulation.enable && runout_skip_draw()' in rsp

flush = gsp[gsp.index('void gSPFlushTriangles()'):gsp.index('static\nvoid _gSPCombineMatrices()')]
policy = core[core.index('static unsigned runout_low'):core.index('void retro_init(void)')]
test = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
enum { RETRO_ENVIRONMENT_SET_AUDIO_BUFFER_STATUS_CALLBACK = 62, RDP_PLUGIN_GLIDEN64 = 1 };
static int current_rdp_type = RDP_PLUGIN_GLIDEN64;
typedef void (*report_t)(bool, unsigned, bool);
struct retro_audio_buffer_status_callback { report_t callback; };
static report_t report;
static bool supported;
static bool environ_cb(int cmd, struct retro_audio_buffer_status_callback *cb) {
    assert(cmd == 62);
    report = cb && supported ? cb->callback : NULL;
    return supported;
}
''' + policy + r'''
static bool step(unsigned fill, bool low) {
    report(true, fill, low);
    return runout_skip_draw();
}
// Test the real flush decision with a minimal command stream.
#define DebugMsg(...)
enum { G_TRI1, G_TRI2, G_TRIX, G_QUAD, CHANGE_COLOR };
enum { F3DEX2 = 2, G_SHADE = 4, G_LIGHTING = 0x20000, G_SHADING_SMOOTH = 0x200,
       ELEMBUFF_SIZE = 1024 };
struct { unsigned geometryMode; } gSP;
struct { unsigned nextCmd; bool LLE; } RSP;
struct { int type; int getMicrocodeType() { return type; } } GBI;
struct {
    struct { bool enableCoverage; } generalEmulation;
    struct { bool enable; } frameBufferEmulation;
} config;
struct Drawer {
    unsigned count;
    Drawer& getDrawer() { return *this; }
    unsigned getTrianglesCount() { return count; }
    void drawTriangles() { count = 0; }
} drawer;
Drawer& dwnd() { return drawer; }
''' + flush + r'''
static bool joined(unsigned cmd, unsigned mode = 0, unsigned count = 6) {
    drawer.count = count;
    RSP.nextCmd = cmd;
    gSP.geometryMode = mode;
    gSPFlushTriangles();
    return drawer.count != 0;
}
int main(void) {
    GBI.type = F3DEX2;
    assert(!joined(G_TRI2));
    runout_graphics = true;
    assert(joined(G_TRI1) && joined(G_TRI2));
    assert(!joined(CHANGE_COLOR) && !joined(G_TRI2, 0, 1020));
    assert(!joined(G_TRI2, G_SHADE) && !joined(G_TRI2, G_LIGHTING));
    config.generalEmulation.enableCoverage = true;
    assert(!joined(G_TRI2));
    config.generalEmulation.enableCoverage = false;
    config.frameBufferEmulation.enable = true;
    assert(!joined(G_TRI2));
    config.frameBufferEmulation.enable = false;
    GBI.type = F3DEX2 + 1;
    assert(!joined(G_TRI2));
    assert(joined(G_TRI2, G_SHADING_SMOOTH) && !joined(CHANGE_COLOR, G_SHADING_SMOOTH));

    unsetenv("RUNOUT_N64_GAME");
    runout_start();
    assert(!report && !runout_graphics);
    setenv("RUNOUT_N64_GAME", "Excitebike 64.z64", 1);
    runout_start();
    assert(!report && runout_graphics && !runout_skip_draw());
    runout_stop();
    supported = true;
    for (int world = 1; world >= 0; --world) {
        setenv("RUNOUT_N64_GAME", world ? "crusnwrld.z64" : "Any Racing Game.v64", 1);
        runout_start();
        assert(report && runout_graphics);
        for (int i = 0; i < 60; ++i) assert(!step(10, true));
        assert(!step(50, false));
        assert(!step(33, false));
        report(false, 0, true);
        assert(!runout_skip_draw());
        // A loading gap only changes the skip limit for Cruis'n World.
        for (int i = 0; i < 24; ++i) report(true, 70, false);
        assert(step(10, true));
        assert(!step(10, true) && !step(10, true));
        assert(step(10, true));
        assert(!step(10, true));
        assert(step(10, true) == world);
        for (int i = 0; i < 100; ++i) assert(!step(70, false));
        runout_stop();
        assert(!report && !runout_graphics && !runout_skip_draw());
    }
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / 'n64'
    subprocess.run([*shlex.split(os.environ.get('CXX', 'c++')), '-std=c++11', '-x', 'c++', '-',
                    '-o', exe], input=test, text=True, check=True)
    subprocess.run([exe], check=True)
print('PASS N64 triangle batching, shading, state changes and buffer limit')
print('PASS N64 audio feedback, skip limits, recovery and fallback without feedback')
