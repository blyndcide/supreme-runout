"""Test the packaged Flycast controls and cartridge layout without game files."""
import os
from pathlib import Path
import shlex
import subprocess as sp
import tarfile
import tempfile

settings = Path('SYSTEM/config/FlycastLite')
defaults = (settings / 'FlycastLite.opt').read_text()
assert 'reicast_frame_skipping = "disabled"' in defaults
for title in ('4wheelthunder', 'f1wrld', 'f355', 'ftspeed', 'sprally', 'tokyo2'):
    assert (settings / (title + '.opt')).read_text() == defaults.replace(
        'reicast_frame_skipping = "disabled"', 'reicast_frame_skipping = "auto"')
    game = Path('GAMES/GameOverrides/FlycastLite') / (title + '.cfg')
    assert game.read_text().strip() == 'audio_latency = "96"'

# South Park Rally has separate controls for using a pickup and throwing
# the race objective. Keep both accessible while the accelerator is held.
rally = Path('GAMES/ControlRemaps/FlycastLite/sprally.rmp').read_text().splitlines()
for button, target in [('x', 9), ('a', 5), ('b', 4), ('r2', 0), ('l2', 8),
                       ('up', 1), ('down', 12), ('start', 3)]:
    assert f'input_player1_btn_{button} = "{target}"' in rally, button
assert (settings / 'Hydro Thunder (USA).opt').read_text() == defaults.replace(
    'per-strip (fast, least accurate)', 'per-triangle (normal)')
assert (settings / 'sonicr.opt').read_text() == defaults.replace(
    'reicast_digital_triggers', 'reicast_digital_steering = "enabled"\nreicast_digital_triggers')
assert [f.stem for f in settings.glob('*.opt')
        if 'reicast_digital_steering = "enabled"' in f.read_text()] == ['sonicr']

with tarfile.open('sources/flycast.tar.gz') as archive:
    def source(name):
        return archive.extractfile('flycast/core/' + name).read().decode()

    lib = source('libretro/libretro.cpp')
    cart = source('hw/naomi/naomi_cart.cpp')
    renderer = source('rend/gles/gles.cpp')
    pvr = source('hw/pvr/Renderer_if.cpp')
    assert 'rend_frame(_pvrrc, strip) && !strip' in pvr
    finish = pvr.index('FinishRender(_pvrrc);')
    assert finish < pvr.index('re.Set();', finish) < pvr.index('_pvrrc=0;', finish)
    assert '!ctx->rend.isRTT && skip_display_for_audio()' in renderer
    assert 'DC_PLATFORM_ATOMISWAVE' in renderer
    assert 'new SparseCart<AWCartridge>' in cart

audio = lib[lib.index('#ifndef RETRO_ENVIRONMENT_SET_AUDIO_BUFFER_STATUS_CALLBACK'):
            lib.index('void FlushCache();')]
steering = lib[lib.index('struct DigitalSteering'):lib.index('static DigitalSteering steering;')]
strips = pvr[pvr.index('static bool firstDisplayStrip'):pvr.index('static bool rend_frame')]
sparse = cart[cart.index('#include <sys/syscall.h>'):
              cart.index('#endif\n\nstatic bool naomi_cart_LoadZip')]
test = r'''
#include <algorithm>
#include <cassert>
#include <cerrno>
#include <cstdint>
#include <cstring>
#include <fcntl.h>
#include <memory>
#include <string>
#include <sys/mman.h>
#include <unistd.h>
#define NOTICE_LOG(...)
#define ERROR_LOG(...)
#define WARN_LOG(...)
using u8 = uint8_t;
using s8 = int8_t;
using u32 = uint32_t;
struct ArchiveFile {
    const u8 *src;
    u32 left;
    u32 Read(u8 *to, u32 n) {
        if (n > left) n = left;
        if (n > 4096) n = 4096;
        memcpy(to, src, n);
        src += n;
        left -= n;
        return n;
    }
};
struct Board {
    u8 *RomPtr = nullptr;
    u32 RomSize = 0;
    explicit Board(u32 size) { assert(!size); }
    virtual ~Board() { assert(!RomPtr); }
};
static bool support;
static void *registered;
static bool environ_cb(unsigned cmd, void *cb) {
    assert(cmd == 62);
    if (support) registered = cb;
    return support;
}
enum { DC_PLATFORM_DREAMCAST };
struct { int System; } settings;
struct { char product_number[10]; } ip_meta;
''' + audio + sparse + steering + strips + r'''
int main() {
    memcpy(ip_meta.product_number, "MK-5114950", 10);
    assert(firstDisplayStrip(415, 478) && !firstDisplayStrip(0, 415));
    assert(!firstDisplayStrip(0, 63));
    memcpy(ip_meta.product_number, "T-8110N   ", 10);
    assert(firstDisplayStrip(0, 63) && !firstDisplayStrip(64, 479));
    assert(!firstDisplayStrip(0, 479) && !firstDisplayStrip(415, 478));
    settings.System = 1;
    assert(!firstDisplayStrip(0, 63));

    // Each 30 Hz steering decision spans two Dreamcast video refreshes.
    // Repeated controller reads must not advance the turn.
    for (int position : {0, 1773, 5889, 14379, 23772, 32767}) {
        DigitalSteering left, right;
        int turns = 0;
        for (u32 i = 0; i < 32767; ++i) {
            u32 tick = 2 * i - 16; // Include counter wraparound.
            int x = right.read(position, tick);
            assert(x == 0 || x == 127);
            assert(right.read(position, tick) == x);
            assert(right.read(position, tick + 1) == x);
            assert(left.read(-position, tick) == -x);
            turns += x != 0;
        }
        assert(turns == position);
    }
    DigitalSteering wheel;
    assert(wheel.read(-32768, 0) == -127);
    assert(wheel.read(32767, 1) == 127);
    assert(wheel.read(0, 2) == 0);
    assert(wheel.read(14379, 2) == 127);
    assert(wheel.read(14379, 4) == 0);

    set_audio_feedback(true);
    assert(!registered && !skip_display_for_audio());
    support = true;
    set_audio_feedback(true);
    auto report = static_cast<retro_audio_buffer_status_callback *>(registered)->callback;
    report(false, 0, true);
    assert(!skip_display_for_audio());
    report(true, 33, false);
    assert(!skip_display_for_audio());
    report(true, 32, false);
    assert(skip_display_for_audio());
    report(true, 15, true);
    assert(!skip_display_for_audio());
    report(true, 50, true);
    assert(skip_display_for_audio() && !skip_display_for_audio());
    report(true, 75, false);
    assert(!skip_display_for_audio());
    report(true, 0, true);
    set_audio_feedback(false);
    assert(!registered && !skip_display_for_audio());

    constexpr u32 block = 64 * 1024;
    u8 chip[3 * block] = {};
    chip[block + 5] = 42;
    memset(chip + 2 * block, 0xff, block);
    for (RomCache cache : {RomCache::None, RomCache::CrazyTaxi, RomCache::FasterThanSpeed}) {
        SparseCart<Board> cart(cache);
        auto& loader = cart.storage;
        assert(loader.reserve(6 * block));
        ArchiveFile file{chip, sizeof(chip)};
        assert(loader.loadChip(file, block, sizeof(chip)));
        assert(!loader.loadChip(file, block, sizeof(chip)));
        assert(loader.finish());
        assert(!memcmp(cart.RomPtr + block, chip, sizeof(chip)));
        // Leading and trailing gaps read as erased flash. Writing a private
        // page must never alter another gap or the identical chip data.
        assert(cart.RomPtr[0] == 255 && cart.RomPtr[cart.RomSize - 1] == 255);
        cart.RomPtr[0] = 9;
        assert(cart.RomPtr[3 * block] == 255 && cart.RomPtr[5 * block] == 255);
    }

    // Use synthetic adjacent data on both sides of the cached interval.
    // An absent cache is built once, a valid one stays in place, and a
    // corrupted file of the correct length must be replaced before mapping.
    auto load = [&](RomCache mode, u32 size, u32 begin, u32 end, const char *path) {
        setenv("NAOMI_BOOT_CACHE", path, 1);
        unsetenv("NAOMI_COLD_CACHE");
        SparseCart<Board> cart(mode);
        auto& loader = cart.storage;
        assert(loader.reserve(size));
        memset(chip, 11, block);
        memset(chip + block, 22, block);
        ArchiveFile first{chip, 2 * block};
        assert(loader.loadChip(first, begin - block, 2 * block));
        memset(chip, 33, block);
        memset(chip + block, 44, block);
        ArchiveFile last{chip, 2 * block};
        assert(loader.loadChip(last, end - block, 2 * block));
        assert(loader.finish());
        assert(cart.RomPtr[begin - 1] == 11 && cart.RomPtr[begin] == 22);
        assert(cart.RomPtr[end - 1] == 33 && cart.RomPtr[end] == 44);
        assert(cart.RomPtr[begin + block] == 255);
        cart.RomPtr[begin] = 99;
    };
    constexpr u32 mib = 1U << 20;
    auto run = [&](const char *file) {
        load(RomCache::FasterThanSpeed, 144*mib, 16*mib, 48*mib, file);
    };
    auto check = [&](const char *file) {
        struct stat st{};
        int fd = open(file, O_RDONLY);
        assert(fd >= 0 && !fstat(fd, &st) && st.st_size == 2 * block);
        assert(read(fd, chip, 2 * block) == 2 * block);
        close(fd);
        for (u32 i = 0; i < 2 * block; ++i)
            assert(chip[i] == (i < block ? 22 : 33));
        return st.st_ino;
    };
    run("speed");
    auto inode = check("speed");
    run("speed");
    assert(check("speed") == inode);
    int fd = open("speed", O_WRONLY);
    assert(fd >= 0 && write(fd, "!", 1) == 1);
    close(fd);
    run("speed");
    assert(check("speed") != inode);
    run("missing/speed");
    load(RomCache::None, 144*mib, 16*mib, 48*mib, "unused");
    load(RomCache::FasterThanSpeed, 136*mib, 16*mib, 48*mib, "unused");
    assert(access("unused", F_OK) == -1);
    load(RomCache::CrazyTaxi, 136*mib, 4*mib, 88*mib, "taxi");
    check("taxi");
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / 'flycast'
    sp.run([*shlex.split(os.environ.get('CXX', 'c++')), '-std=c++11', '-x', 'c++',
            '-', '-o', exe], input=test, text=True, check=True)
    sp.run([exe], cwd=tmp, check=True)
print('PASS Sonic R steering strength, direction, timing, centering and full lock')
print('PASS Toy Racer and Vanishing Point display strips')
print('PASS Flycast presets, audio feedback recovery and sparse cartridge layout')
