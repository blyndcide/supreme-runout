"""Test the packaged Flycast GLES strip joiner without a GPU, games or firmware."""
from pathlib import Path
import os
import shlex
import subprocess
import sys
import tarfile
import tempfile

archive = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('sources/flycast.tar.gz')
with tarfile.open(archive) as source:
    def read(name):
        return source.extractfile('flycast/core/' + name).read().decode()

    structs = read('hw/pvr/ta_structs.h')
    ctx = read('hw/pvr/ta_ctx.h')
    helpers = read('hw/pvr/helper_classes.h')
    strips = read('rend/gles/strips.h')

# Compile the actual polygon format, index storage and joining routine.
code = r'''
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <random>
#include <vector>

using u8 = uint8_t;
using u32 = uint32_t;
using u64 = uint64_t;
#define __forceinline inline
#define NOINLINE
#define WARN_LOG(...)
#include "helper_classes.h"
'''
code += structs[structs.index('#pragma pack(push'):structs.index('struct Ta_Dma')]
code += '\n#pragma pack(pop)\n'
code += ctx[ctx.index('struct PolyParam'):ctx.index('struct ModifierVolumeParam')]
code += r'''
#include "strips.h"

using Triangle = std::array<u64, 9>;

// Walk the strip in draw order. Odd triangles reverse winding. Repeating an
// endpoint only adds degenerate triangles, which must not affect this list.
static std::vector<Triangle> triangles(const List<u32>& indices,
                                       const std::vector<PolyParam>& polys) {
    std::vector<Triangle> out;
    for (const auto& p : polys) {
        assert(p.first + p.count <= u32(indices.used()));
        for (u32 i = 0; i + 2 < p.count; ++i) {
            const auto *t = indices.head() + p.first + i;
            u32 a = t[i & 1], b = t[1 - (i & 1)], c = t[2];
            if (a != b && b != c && a != c)
                out.push_back({a, b, c, p.pcw.full, p.isp.full, p.tsp.full,
                               p.tcw.full, p.texid, p.tileclip});
        }
    }
    return out;
}

static unsigned check(List<u32>& indices, std::vector<PolyParam>& polys) {
    auto before = triangles(indices, polys);
    std::vector<u32> original(indices.begin(), indices.end());
    joinStrips(indices, polys.data(), polys.size());
    assert(!*indices.overrun && indices.avail >= 0);
    assert(indices.used() >= int(original.size()));
    assert(std::equal(original.begin(), original.end(), indices.begin()));
    assert(before == triangles(indices, polys));
    return before.size();
}

static void pairTest(u32 length, bool reverse, int spare, int change) {
    bool overflow = false;
    List<u32> indices;
    indices.Init(length + 4 + spare, &overflow, "pair");
    for (u32 i = 0; i < length + 4; ++i)
        *indices.Append() = i;
    std::vector<PolyParam> p(2);
    p[0].first = reverse ? 4 : 0;
    p[0].count = length;
    p[1].first = reverse ? 0 : length;
    p[1].count = 4;
    switch (change) {
        case 1: p[1].pcw.full = 1; break;
        case 2: p[1].isp.full = 1; break;
        case 3: p[1].tsp.full = 1; break;
        case 4: p[1].tcw.full = 1; break;
        case 5: p[1].texid = 1ULL << 40; break;
        case 6: p[1].tileclip = 1; break;
        case 7: p[0].pcw.Volume = p[1].pcw.Volume = 1; break;
    }
    check(indices, p);
    unsigned needed = (reverse ? 0 : length) + 4 + 2 + (length & 1);
    bool merge = change == 0 && unsigned(spare) >= needed;
    assert(p[1].count == (merge ? 0u : 4u));
    assert(indices.avail == (merge ? spare - int(needed) : spare));
    indices.Free();
}

int main() {
    for (u32 length : {3, 4, 5, 6})
        for (bool reverse : {false, true})
            for (int spare = 0; spare <= 16; ++spare)
                for (int change = 0; change < 8; ++change)
                    pairTest(length, reverse, spare, change);

    std::mt19937 random(4872);
    unsigned total = 0;
    for (int trial = 0; trial < 15000; ++trial) {
        bool overflow = false;
        List<u32> indices;
        indices.Init(100 + random() % 1500, &overflow, "random");
        std::vector<PolyParam> polys;
        PolyParam p{};
        for (int n = 0; n < 100; ++n) {
            unsigned count = random() % 19;
            if (indices.avail < int(count))
                break;
            if (random() % 6 == 0) {
                switch (random() % 7) {
                    case 0: p.pcw.Volume = !p.pcw.Volume; break;
                    case 1: p.pcw.full = random(); break;
                    case 2: p.isp.full = random(); break;
                    case 3: p.tsp.full = random(); break;
                    case 4: p.tcw.full = random(); break;
                    case 5: p.tileclip = random(); break;
                    case 6: p.texid = random(); break;
                }
            }
            p.first = indices.used();
            p.count = count;
            for (unsigned i = 0; i < count; ++i)
                *indices.Append() = random() % 125;
            polys.push_back(p);
        }
        if (trial & 1)
            std::shuffle(polys.begin(), polys.end(), random);
        total += check(indices, polys);
        indices.Free();
    }
    std::printf("PASS Flycast GLES strip joins, 1088 pairs, 15000 lists, "
                "%u ordered triangles\n", total);
}
'''
with tempfile.TemporaryDirectory() as temp:
    path = Path(temp)
    (path / 'helper_classes.h').write_text(helpers)
    (path / 'strips.h').write_text(strips)
    (path / 'test.cpp').write_text(code)
    compiler = shlex.split(os.environ.get('CXX', 'c++'))
    subprocess.run(compiler + ['-std=c++17', '-O2', '-UNDEBUG', 'test.cpp', '-o', 'test'],
                   cwd=path, check=True)
    subprocess.run([path / 'test'], cwd=path, check=True)
