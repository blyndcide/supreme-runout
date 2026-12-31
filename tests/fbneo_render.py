"""Exercise the packaged FBNeo renderers on synthetic tiles without game data."""
from pathlib import Path
import os
import shlex
import subprocess
import sys
import tarfile
import tempfile

archive = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('sources/fbneo.tar.gz')
with tarfile.open(archive) as source:
    taito = source.extractfile('fbneo/src/burn/drv/taito/pc080sn.cpp').read().decode()
    jaleco = source.extractfile('fbneo/src/burn/drv/pst90s/d_cischeat.cpp').read().decode()

# Compile the actual loops. The board stores 68000 words in host byte order.
code = r'''
#include <cstdint>
#include <cstdio>
#include <cstring>
using UINT8 = uint8_t;
using UINT16 = uint16_t;
using UINT32 = uint32_t;
using INT32 = int32_t;
#define PC080SN_MAX_CHIPS 2
#define BURN_ENDIAN_SWAP_INT16(x) (x)
static INT32 nScreenWidth = 320, nScreenHeight = 240;
static UINT16 screen[320*240], priority[320*240], ram[2][0x8000], colours[256];
static UINT8 pixels[0x2000*64], mask[320*240];
static UINT16 *pTransDraw = screen;
static UINT8 *pPrioDraw = mask, *DrvScrRAM[3];
static INT32 scroll_flag[3], scroll_factor_8x8[3], scrollx[3], scrolly[3], screen_adjust_y;
struct GenericTilesGfx { UINT8 *gfxbase; INT32 code_mask, depth, color_offset; };
static GenericTilesGfx GenericGfxData[3];
'''
code += taito[taito.index('UINT8 *PC080SNRam'):taito.index('void PC080SNDrawBgLayer(')]
code += taito[taito.index('static UINT16 TopspeedGetRoadPixelColour'):]
code += jaleco[jaleco.index('static void RenderZoomedSprite1'):jaleco.index('static void cischeat_draw_road')]
code += r'''
static UINT32 seed = 0x31415926;
static UINT32 randomWord() {
    seed ^= seed << 13;
    seed ^= seed >> 17;
    seed ^= seed << 5;
    return seed;
}
static void report() {
    uint64_t hash = 14695981039346656037ULL;
    for (int i = 0; i < nScreenWidth * nScreenHeight; i++) {
        hash = (hash ^ screen[i]) * 1099511628211ULL;
        hash = (hash ^ priority[i]) * 1099511628211ULL;
        hash = (hash ^ mask[i]) * 1099511628211ULL;
    }
    std::printf("%016llx\n", (unsigned long long)hash);
}
int main() {
    for (auto &v : pixels) v = randomWord() & 15;
    for (int chip = 0; chip < 2; chip++) {
        PC080SNRam[chip] = (UINT8*)ram[chip];
        PC080SNNumTiles[chip] = 0x2000;
        PC080SNCols[chip] = 64;
        PC080SNYOffset[chip] = 8;
        for (auto &v : ram[chip]) v = randomWord();
        FgScrollX[chip] = -241;
        FgScrollY[chip] = 502;
        BgScrollX[chip] = 507;
        BgScrollY[chip] = -67;
    }
    for (int i = 0; i < 256; i++) colours[i] = (i & 1) ? 0xffe0 | i : i;
    TopspeedDrawLayer(1, 1, pixels, nullptr, priority, 1);
    report();
    TopspeedDrawLayer(1, 0, pixels, colours, priority, 4);
    report();
    TopspeedDrawLayer(0, 1, pixels, colours, priority, 4);
    report();
    TopspeedDrawLayer(0, 0, pixels, nullptr, priority, 8);
    report();

    nScreenWidth = 256;
    nScreenHeight = 224;
    DrvScrRAM[0] = (UINT8*)ram[0];
    GenericGfxData[0] = {pixels, 0x1fff, 4, 0x700};
    scroll_factor_8x8[0] = 4;
    for (int mode = 0; mode < 8; mode++) {
        scroll_flag[0] = (mode & 3) | ((mode & 4) << 2);
        scrollx[0] = -83 + mode;
        scrolly[0] = 504 + mode;
        draw_layer(0, 0, 3);
        report();
    }
    UINT8 shadow[16];
    std::memset(shadow, 1, sizeof shadow);
    shadow[0] = 2;
    shadow[15] = 0;
    for (int i = 0; i < 128; i++) {
        int x = int(randomWord() % 304) - 24;
        int y = int(randomWord() % 272) - 24;
        int zx = (1 + randomWord() % 48) * 4096;
        int zy = (1 + randomWord() % 48) * 4096;
        RenderZoomedSprite1(screen, pixels, i, 0x400, x, y, i & 1, i & 2, 16, 16, zx, zy, shadow);
    }
    report();
}
'''
with tempfile.TemporaryDirectory() as temp:
    path = Path(temp)
    (path / 'render.cpp').write_text(code)
    compiler = shlex.split(os.environ.get('CXX', 'c++'))
    subprocess.run(compiler + ['-std=c++17', '-O2', 'render.cpp', '-o', 'render'], cwd=path, check=True)
    actual = subprocess.check_output([path / 'render'], text=True).splitlines()

# Golden colour and priority checksums from the original FBNeo e1be567 routines.
expected = '''
7c203107bad4a6dc c6a64fc4968fd55f f9fe62284f093a04 1dde53b677ea0813
3aa91bb0889356c5 78bb819b510db58a bedcccc10f624350 a7924df7e86f27ca
57993b3754ff5e0b cbc80eeb109a9ee0 3688910719b0f69c fde898886e5aee5d
eafab17f89c8ed78
'''.split()
assert actual == expected, (actual, expected)
print('PASS Full Throttle layers, road colours and priorities, Big Run maps and zoomed sprites')
