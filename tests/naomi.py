"""Exercise the SD layout with placeholders, never real ROMs or firmware."""
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess as sp
import tarfile
import tempfile

# Both Atomiswave titles need the calibration record and its companion flash.
# Reject extra saves, pedal ranges stuck at full travel and cabinet bookkeeping.
presets = Path('runtime/flycast-lite/saves/reicast')
axes = {'ftspeed': (0x2810, 0x2816, 0x281a), 'maxspeed': (0x2210, 0x2214, 0x2218)}
assert {p.name for p in presets.iterdir()} == {
    f'{game}.zip.{ext}' for game in axes for ext in ('nvmem', 'nvmem2')}
for game, offsets in axes.items():
    sram = (presets / f'{game}.zip.nvmem').read_bytes()
    flash = (presets / f'{game}.zip.nvmem2').read_bytes()
    assert len(sram) == 128 * 1024 and len(flash) == 64 * 1024
    assert not any(sram[0xdc:offsets[0] - 16])
    for offset in offsets:
        assert sram[offset:offset + 4] == bytes.fromhex('80 ff 7f 00'), game
    assert flash[0x8020:0x8040].rstrip() == (
        b'FASTER THAN SPEED' if game == 'ftspeed' else b'MAXIMUM SPEED')
    assert set(flash[:0x8000] + flash[0x8040:0xa000] + flash[0xa00c:]) == {255}
print('PASS clean Atomiswave wheel and pedal calibration pairs')

name = 'Crazy Taxi (NAOMI)'
rom = f'dreamcast/{name}/crzytaxi.zip'
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    card = root / 'roms'
    card.mkdir()
    src = root / 'input'
    src.mkdir()
    copier = shutil.copy('GAMES/copy-games.sh', card)
    shutil.copy('GAMES/games.json', card)
    extras = {'jambo.zip': 'Jambo! Safari (NAOMI)', 'ftspeed.zip': 'Faster Than Speed (Atomiswave)',
              'maxspeed.zip': 'Maximum Speed (Atomiswave)'}
    for file in ('crzytaxi.zip', 'naomi.zip', 'awbios.zip', 'unrelated.zip', *extras):
        (src / file).write_bytes(b'PK-test')
    sp.run(['sh', copier], input=f'{src}\ny\n\n', text=True, check=True, stdout=sp.PIPE)
    assert (card / rom).is_file(), 'NAOMI game not copied'
    assert not list(card.rglob('unrelated.zip'))
    assert json.loads((card / 'games.json').read_text())[name]['rom'] == 'crzytaxi.zip'
    lite = root / 'flycast-lite'
    dc = lite / 'system/dc'
    dc.mkdir(parents=True)
    for _ in range(2):
        sp.run(['sh', 'SYSTEM/sdl/bios.sh', root], check=True)
        assert (dc / 'naomi.zip').read_bytes() == b'PK-test'
        assert (dc / 'awbios.zip').read_bytes() == b'PK-test'
        for bios in ('naomi.zip', 'awbios.zip'):
            (card / 'bios' / bios).write_bytes(b'PK-changed')
    shutil.copy('SYSTEM/flycast-lite/lite.cfg', lite)
    (lite / 'flycast_libretro.so').touch()
    shutil.copytree('SYSTEM/config/FlycastLite', root / 'config/FlycastLite')
    frontend = root / 'retroarch'
    frontend.write_text('#!/bin/sh\necho "$FLYCAST_PROFILE_DIR|$NAOMI_BOOT_CACHE|$NAOMI_COLD_CACHE|$@"\n')
    frontend.chmod(0o755)
    def launch(path):
        return sp.check_output(['sh', 'SYSTEM/sdl/run.sh', 'flycast-lite', 'native', path],
                               env=dict(os.environ, TEST_ROOT=tmp), text=True).strip().split('|')
    pool, boot, cold, args = launch(rom)
    assert pool == str(lite / 'shader-pool') and boot == str(lite / 'taxi-boot.v1')
    assert cold == str(lite / 'taxi-cold.v1') and args.endswith(str(card / rom))
    assert '640x480' in (root / 'naomi-640x480.opt').read_text()
    for archive, title in extras.items():
        path = f'dreamcast/{title}/{archive}'
        assert (card / path).is_file()
        expected = str(lite / 'ftspeed-boot.v1') if archive == 'ftspeed.zip' else ''
        assert launch(path)[:3] == [pool, expected, '']
        remap = Path('GAMES/ControlRemaps/FlycastLite') / (Path(archive).stem + '.rmp')
        assert 'input_player1_btn_b = "2"' in remap.read_text()
    (card / 'dreamcast/other.chd').touch()
    assert launch('dreamcast/other.chd')[:3] == [pool, '', '']
    (card / 'dreamcast/ftspeed.zip').touch()
    assert launch('dreamcast/ftspeed.zip')[:3] == [pool, '', '']
cache = Path('runtime/flycast-lite/shader-pool')
assert set(cache.iterdir()) == {cache / f'program-{i}.bin' for i in range(43)}
print('PASS NAOMI import, shared shader pool, launch and cache isolation')

# Exercise the actual cabinet button handler without needing the BIOS or ROM.
with tempfile.TemporaryDirectory() as tmp:
    with tarfile.open('sources/flycast.tar.gz') as archive:
        def read(name):
            return archive.extractfile('flycast/core/' + name).read()
        Path(tmp, 'libretro.h').write_bytes(read('libretro-common/include/libretro.h'))
        maple = read('hw/maple/maple_devs.h').decode()
        core = read('libretro/libretro.cpp').decode()
        inputs = read('hw/naomi/naomi_roms_input.h').decode()
    # NAOMI uses separate direction contacts. Dreamcast A/B do not apply.
    taxi = inputs.split('InputDescriptors crzytaxi_inputs = {')[1].split('};')[0]
    assert 'NAOMI_UP_KEY, "DRIVE GEAR"' in taxi and 'NAOMI_DOWN_KEY, "REVERSE GEAR"' in taxi
    ports = core.split('static const uint32_t nao_joymap[] =')[1].split('};')[0]
    for pad, contact in [('UP', 'UP'), ('DOWN', 'DOWN'), ('SELECT', 'COIN'), ('START', 'START')]:
        assert any(f'JOYPAD_{pad} ' in line and f'NAOMI_{contact}_KEY' in line for line in ports.splitlines())
    print('PASS NAOMI Crazy Taxi gear, coin and start contacts')
    for name in ('ftspeed', 'maxspeed'):
        buttons = inputs.split('InputDescriptors '+name+'_inputs = {')[1].split('};')[0]
        assert 'AWAVE_UP_KEY, "HIGH ' in buttons and 'AWAVE_DOWN_KEY, "LOW ' in buttons
        preset = Path('GAMES/ControlRemaps/FlycastLite', name+'.rmp').read_text().splitlines()
        assert 'input_player1_btn_up = "5"' in preset and 'input_player1_btn_down = "4"' in preset
        assert 'input_player1_btn_b = "2"' in preset  # Left orange still inserts a coin.
        if name == 'ftspeed':
            assert 'AWAVE_BTN0_KEY, "BOOST"' in buttons and '/* JOYPAD_B      */ AWAVE_BTN0_KEY' in core
            assert 'input_player1_btn_x = "-1"' in preset and 'input_player1_btn_a = "0"' in preset
    print('PASS Atomiswave low/high and Faster Than Speed right orange boost')
    # Jambo uses P2's direction contacts for the P1 lever. Button 1 must
    # reach the throw contact or the game treats it as a pause toggle.
    jambo = inputs.split('InputDescriptors jambo_inputs = {')[1].split('};')[0]
    assert '{ NAOMI_BTN0_KEY, "THROW ROPE", NAOMI_DOWN_KEY }' in jambo
    assert '{ NAOMI_UP_KEY, "LEVER UP", NAOMI_DOWN_KEY }' in jambo
    assert '{ NAOMI_DOWN_KEY, "LEVER DOWN", NAOMI_UP_KEY }' in jambo
    remap = Path('GAMES/ControlRemaps/FlycastLite/jambo.rmp').read_text().splitlines()
    assert 'input_player1_btn_x = "0"' in remap and 'input_player1_btn_a = "-1"' in remap
    print('PASS Jambo red and shifter rope contacts')
    keys = maple[maple.index('enum NAOMI_KEYS'):maple.index('enum AWAVE_KEYS')]
    handler = core[core.index('struct CabinetTestKeys'):core.index('static CabinetTestKeys cabinetKeys')]
    camera = core[core.index('struct TaxiCamera'):core.index('static TaxiCamera taxiCamera')]
    assert 'taxiDisc = !strcasecmp(g_base_name, "crazytaxi.chd")' in core
    assert 'if (port == 2 && taxiDisc)' in core
    assert 'ret |= taxiCamera.poll(input_cb(0, RETRO_DEVICE_JOYPAD, 0, RETRO_DEVICE_ID_JOYPAD_R3))' in core
    test = r'''
#include "libretro.h"
#include <cassert>
#include <initializer_list>
using u32 = uint32_t;
static long long now;
static long long cabinetMicros() { return now; }
''' + keys + handler + camera + r'''
int main() {
    const int right = 1 << RETRO_DEVICE_ID_JOYPAD_B;
    const int brake = 1 << RETRO_DEVICE_ID_JOYPAD_L2;
    const int start = 1 << RETRO_DEVICE_ID_JOYPAD_START;
    // Controller C needs Start plus Dreamcast B, Y, A. The lever and
    // right orange still send their own gear inputs on controller A.
    TaxiCamera view;
    for (int cycle = 0; cycle < 2; ++cycle) {
        for (int key : {RETRO_DEVICE_ID_JOYPAD_A, RETRO_DEVICE_ID_JOYPAD_X, RETRO_DEVICE_ID_JOYPAD_B}) {
            assert(view.poll(false) == 0);
            for (int held = 0; held < 120; ++held)
                assert(view.poll(true) == (start | (1 << key)));
            assert(view.poll(false) == 0);
        }
    }
    for (int left : {1 << RETRO_DEVICE_ID_JOYPAD_SELECT, 1 << RETRO_DEVICE_ID_JOYPAD_A}) {
        CabinetTestKeys keys;
        auto check = [&](int16_t pad, u32 special, int remaining = 0) {
            assert(keys.poll(pad) == special);
            assert(pad == remaining);
        };
        const int both = left | right;
        check(start, 0, start);
        check(0, 0);
        check(brake, 0, brake);
        check(left, 0, left);
        for (int i = 0; i < 3; ++i) {
            check(both | brake, NAOMI_SERVICE_KEY);
            check(both, 0);
        }
        check(left, 0);  // Releasing one orange must not insert a coin.
        check(0, 0);
        check(start, 0, start);
        check(0, 0);
        check(both | start, 0);
        now += 1999999;
        check(both | start, 0);
        ++now;
        check(both | start, NAOMI_TEST_KEY);
        check(both | brake, 0);  // Do not jump straight from Test to Service.
        check(0, 0);
        check(both | brake, NAOMI_SERVICE_KEY);
        check(0, 0);
    }
}
'''
    sp.run([*shlex.split(os.environ.get('CXX', 'c++')), '-std=c++11', '-x', 'c++',
            '-', '-o', 'buttons'], cwd=tmp, input=test, text=True, check=True)
    sp.run(['./buttons'], cwd=tmp, check=True)
print('PASS NAOMI repeated Service presses, Test timing and normal inputs')
print('PASS Dreamcast Crazy Taxi controller C camera cycle, hold and release')
