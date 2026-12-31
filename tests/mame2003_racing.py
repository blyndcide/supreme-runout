"""Exercise the MAME racing optimizations with synthetic inputs and a host C compiler."""
from pathlib import Path
import os
import shlex
import subprocess
import sys
import tarfile
import tempfile


def fragment(path, begin, end):
    text = files[path]
    first = text.index(begin)
    return text[first:text.index(end, first)]


archive = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("sources/mame2003.tar.gz")
paths = ("drawgfx.c", "sound/filter.c", "drivers/taito_z.c", "vidhrdw/taitoic.c", "mame-memory.c")
with tarfile.open(archive) as source:
    files = {path: source.extractfile("mame2003/src/" + path).read().decode() for path in paths}

# Test the implementation shipped in the source archive. The harness below
# supplies the CPU registers, memory banks and driver state these helpers read.
code = "".join([
    fragment("drawgfx.c", "static int taito_packed_sprites(", "struct GfxElement *decodegfx("),
    fragment("sound/filter.c", "filter_real filter_compute(", "filter* filter_lp_fir_alloc("),
    fragment("vidhrdw/taitoic.c", "void taito_draw_row_320(", "/* Both games use"),
    fragment("vidhrdw/taitoic.c", "static void runout_road_row(", "void TC0150ROD_draw("),
    fragment("drivers/taito_z.c", "static uint16_t *dblaxle_wait_a;", "#endif"),
    fragment("mame-memory.c", "static INLINE uint16_t *direct_word_pair(", "GENERATE_MEM_HANDLERS_16BIT_LE(16)"),
])

harness = r'''
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
#include <assert.h>
#ifdef __ARM_NEON
#include <arm_neon.h>
#endif
#define INLINE inline
static uint32_t seed = 0x1a2b3c4d;
static uint32_t random32(void) {
    seed ^= seed << 13;
    seed ^= seed >> 17;
    seed ^= seed << 5;
    return seed;
}

/* Minimal scheduler and 68000 register inputs for the two Taito loops. */
#define READ16_HANDLER(name) uint16_t name(unsigned offset, unsigned mem_mask)
enum { M68K_PC, M68K_A5, M68K_PREF_ADDR, M68K_PREF_DATA };
static uint32_t regs[4], ppc, cpu;
static uint16_t op[1024], shared[32], *taitoz_sharedram = shared;
static int budget;
#define cpu_getexecutingcpu() cpu
#define activecpu_get_previouspc() ppc
#define activecpu_get_reg(i) regs[i]
#define cpu_readop16(a) op[(a)/2]
#define activecpu_get_icount() budget
#define activecpu_adjust_icount(delta) (budget += (delta))

/* Two memory banks, a device handler, and a second-level page. */
#define STATIC_RAM 1
#define LEVEL1_INDEX(a,b,m) ((a) >> 11)
static uint32_t mem_amask = 0xffff;
static uint8_t readmem_lookup[32], writemem_lookup[32];
static uint16_t banks[2][32768];
static uint8_t *cpu_bankbase[] = {(uint8_t*)banks[0], (uint8_t*)banks[1]};
struct handler_data {uint32_t offset;};
static struct handler_data rmemhandler16[2], wmemhandler16[2];
static uint32_t addresses[2];
static int accesses;
static uint16_t cpu_readmem24bew_word(uint32_t address) {
    addresses[accesses++] = address;
    return (address >> 1) ^ 0xa551;
}
static void cpu_writemem24bew_word(uint32_t address, uint16_t value) {
    addresses[accesses++] = address;
    assert(value == (accesses == 1 ? 0x1234 : 0xabcd));
}
struct game { const char *name; };
struct machine { struct game *gamedrv; };
static struct game g;
static struct machine m = {&g}, *Machine = &m;
struct GfxLayout { int width, height, planes, charincrement, xoffset[16], yoffset[16], planeoffset[4]; };
struct GfxElement { int height, total_elements; uint32_t *pen_usage; uint8_t *gfxdata; };
#define FILTER_USE_INT
#define FILTER_INT_FRACT 15
typedef int filter_real;
typedef struct {int xcoeffs[26]; unsigned order;} filter;
typedef struct {unsigned prev_mac; int xprev[51];} filter_state;
#include "racing.h"
static void test_sprites(void) {
    static const char *games[] = {"superchs","dblaxle","contcirc","chasehq"};
    struct GfxLayout gl = {0};
    struct GfxElement gfx = {0};
    uint8_t src[128 * 64], dst[128 * 64];
    uint32_t usage[64];
    gfx.total_elements = 64;
    gfx.gfxdata = dst;
    gfx.pen_usage = usage;
    gl.width = 16;
    gl.planes = 4;
    for (int i = 0; i < 4; i++) gl.planeoffset[i] = i * 8;
    for (int i = 0; i < 16; i++) {
        gl.xoffset[i] = i < 8 ? 32 + i : i - 8;
        gl.yoffset[i] = i * 64;
    }
    for (unsigned i = 0; i < sizeof src; i++) src[i] = random32();
    for (int height = 8; height <= 16; height += 8) {
        gfx.height = gl.height = height;
        gl.charincrement = 64 * height;
        for (int i = 0; i < 4; i++) {
            g.name = games[i];
            assert(taito_packed_sprites(&gl));
        }
        gl.xoffset[2]++;
        assert(!taito_packed_sprites(&gl));
        gl.xoffset[2]--;
        g.name = "other";
        assert(!taito_packed_sprites(&gl));
        memset(dst, 0xaa, sizeof dst);
        decode_taito_sprites(&gfx, src);
        for (int t = 0; t < 64; t++) {
            uint32_t used = 0;
            for (int y = 0; y < height; y++) for (int x = 0; x < 16; x++) {
                unsigned pixel = 0;
                for (int plane = 0; plane < 4; plane++) {
                    int bit = t * gl.charincrement + gl.yoffset[y] + gl.xoffset[x] + gl.planeoffset[plane];
                    pixel = pixel * 2 + ((src[bit/8] >> (7-bit%8)) & 1);
                }
                int pos = (t*height+y) * 8 + x/2;
                assert(((dst[pos] >> (x%2 * 4)) & 15) == pixel);
                used |= 1u << pixel;
            }
            assert(usage[t] == used);
        }
    }
    puts("PASS Taito packed sprite nibble order, palette masks and layout guards");
}

static void test_filter(void) {
    filter f;
    filter_state s;
    for (unsigned n = 1; n <= 51; n += 2) {
        f.order = n;
        for (unsigned i = 0; i < n; i++) s.xprev[i] = (int)(random32()%65536) - 32768;
        for (unsigned i = 0; i <= n/2; i++) f.xcoeffs[i] = (int)(random32()%1024) - 512;
        for (unsigned start = 0; start < n; start++) {
            int sum = 0;
            s.prev_mac = start;
            for (unsigned i = 0; i < n; i++) {
                unsigned distance = i < n/2 ? n/2-i : i-n/2;
                sum += s.xprev[(start+n-i)%n] * f.xcoeffs[distance];
            }
            assert(filter_compute(&f, &s) == (sum >> FILTER_INT_FRACT));
        }
    }
    puts("PASS symmetric FIR at every ring position for all supported odd lengths");
}


static void test_loops(void) {
    uint16_t local[2], flag = 0;
    dblaxle_wait_a = local;
    chasehq_wait_b = &flag;
    for (int which = 0; which < 2; which++) {
        uint16_t *words = which ? shared + 22 : local;
        unsigned pc = which ? 0x444 : 0x520;
        int cost = which ? 28 : 24;
        cpu = which ? 2 : 0;
        ppc = pc;
        regs[M68K_PC] = which ? 0x44a : 0x524;
        regs[M68K_A5] = 0x202000;
        regs[M68K_PREF_ADDR] = which ? 0x448 : 0x520;
        regs[M68K_PREF_DATA] = which ? 0x002c60f8 : 0x52ade004;
        op[0x444/2] = 0x52b9; op[0x446/2] = 0x0011;
        op[0x448/2] = 0x002c; op[0x44a/2] = 0x60f8;
        op[0x520/2] = 0x52ad; op[0x522/2] = 0xe004; op[0x524/2] = 0x60fa;
        for (int t = 1; t <= 4096; t++) {
            uint32_t old = t % 2 ? random32() : UINT32_MAX - t % 41;
            uint32_t expected = old;
            int remaining = t;
            while (remaining > 0) {
                expected++;
                remaining -= cost;
                if (remaining > 0) remaining -= 10;
            }
            words[0] = old >> 16; words[1] = old;
            budget = t;
            uint16_t high = which ? dblaxle_wait_b_r(0, 0) : dblaxle_wait_a_r(0, 0);
            assert(budget > 0 && budget <= cost + 10 && high == words[0]);
            uint32_t result = ((uint32_t)high << 16 | words[1]) + 1;
            budget -= cost;
            if (budget > 0) budget -= 10;
            assert(result == expected && budget == remaining);
        }
        for (int j = 0; j < (which ? 4 : 3); j++) {
            budget = 999;
            op[pc/2+j] ^= 1;
            if (which) dblaxle_wait_b_r(0, 0); else dblaxle_wait_a_r(0, 0);
            assert(budget == 999);
            op[pc/2+j] ^= 1;
        }
        budget = 999;
        for (int i = 0; i < 4; i++) {
            if (which && i == M68K_A5) continue;
            regs[i]++;
            if (which) dblaxle_wait_b_r(0, 0); else dblaxle_wait_a_r(0, 0);
            assert(budget == 999);
            regs[i]--;
        }
        if (which) dblaxle_wait_b_r(0, 1); else dblaxle_wait_a_r(0, 1);
        assert(budget == 999);
    }
    ppc = 0x4d8;
    regs[M68K_PC] = 0x4de;
    regs[M68K_PREF_ADDR] = 0x4dc;
    regs[M68K_PREF_DATA] = 0x080467f8;
    op[0x4d8/2] = 0x4a79; op[0x4da/2] = 0x0010;
    op[0x4dc/2] = 0x0804; op[0x4de/2] = 0x67f8;
    for (int t = 1; t <= 4096; t++) {
        budget = t;
        flag = 0;
        assert(chasehq_wait_b_r(0, 0) == 0 && budget == 1 + (t-1)%26);
        budget = t;
        flag = 2;
        assert(chasehq_wait_b_r(0, 0) == 2 && budget == t);
    }
    puts("PASS Double Axle and Chase H.Q. guard checks, counter wrap and residual cycles");
}

static void test_memory(void) {
    for (unsigned i = 0; i < 32; i++) {
        readmem_lookup[i] = writemem_lookup[i] = i % 4;
    }
    rmemhandler16[1].offset = wmemhandler16[1].offset = 2048;
    for (unsigned a = 0; a < 65536; a++) {
        unsigned first = a & 0xfffe, last = (a+2) & 0xfffe;
        unsigned entry = readmem_lookup[first>>11];
        int direct = entry <= 1 && (first>>11) == (last>>11);
        accesses = 0;
        cpu_writemem24bew_long(a, 0x1234abcd);
        if (direct) {
            unsigned index = (first - entry*2048)/2;
            assert(!accesses && banks[entry][index] == 0x1234 && banks[entry][index+1] == 0xabcd);
            assert(cpu_readmem24bew_long(a) == 0x1234abcd && !accesses);
        } else {
            assert(accesses == 2 && addresses[0] == a && addresses[1] == a+2);
            accesses = 0;
            uint32_t high = (uint16_t)((a>>1) ^ 0xa551);
            uint32_t low = (uint16_t)(((a+2)>>1) ^ 0xa551);
            assert(cpu_readmem24bew_long(a) == ((high<<16) | low));
            assert(accesses == 2 && addresses[0] == a && addresses[1] == a+2);
        }
    }
    puts("PASS 65536 RAM pair and ordered fallback cases");
}

static void test_rows(void) {
    uint16_t a[1024], b[320], out[320], expected[320];
    uint8_t mask[1024], pri[320], want[320];
    for (int n = 0; n < 1024; n++) {
        for (int j = 0; j < 1024; j++) {
            a[j] = random32();
            mask[j] = (n%3 == 0 || j%19 < 10) ? 0 : random32();
        }
        uint32_t u = random32(), step = n&1 ? 65536 : random32();
        uint32_t width = n&2 ? 511 : 1023;
        uint16_t bank = n&4 ? 0 : random32();
        int opaque = n&8;
        for (int i = 0; i < 320; i++) {
            out[i] = expected[i] = random32();
            pri[i] = want[i] = random32();
        }
        taito_draw_row_320(out, pri, 5, a, opaque ? NULL : mask, u, step, width, bank);
        for (int i = 0; i < 320; i++, u += step) {
            int x = (u>>16) & width;
            uint16_t pixel = a[x] + bank;
            if (opaque || (mask[x] && pixel < 0x7fff)) { expected[i] = pixel; want[i] = 5; }
        }
        assert(!memcmp(out, expected, sizeof out) && !memcmp(pri, want, sizeof pri));
        for (int i = 0; i < 320; i++) {
            if (i%3 == 0) a[i] = 0x8000;
            if (i%7 == 0) a[i] = 0xf000;
            b[i] = i%5 ? random32() : 0x8000;
            uint16_t value = a[i], top = n&1 ? b[i] : 0x8000;
            if (value == 0x8000 || (top != 0x8000 && (top&0x7000) > (value&0x7000))) value = top;
            value &= 0x8fff;
            if (value < 0x7fff) { expected[i] = value; want[i] = 7; }
        }
        runout_road_row(out, pri, 7, a, n&1 ? b : NULL);
        assert(!memcmp(out, expected, sizeof out) && !memcmp(pri, want, sizeof pri));
    }
    puts("PASS Taito row zoom, clipping, colour wrap and road priority");
}
int main(void) {
    test_sprites();
    test_filter();
    test_rows();
    test_memory();
    test_loops();
}
'''

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / "racing.h").write_text(code)
    (root / "racing.c").write_text(harness)
    compiler = shlex.split(os.environ.get("CC", "cc"))
    subprocess.run(compiler + ["-std=c99", "-O2", "racing.c", "-o", "racing"], cwd=root, check=True)
    subprocess.run([root / "racing"], check=True)
