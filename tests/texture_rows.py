"""Compare the optimized N64 rows with the core's scalar conversions on synthetic TMEM."""
import os
from pathlib import Path
import shlex
import subprocess as sp
import sys
import tarfile
import tempfile

arm = '--arm' in sys.argv
with tarfile.open('sources/mupen64plus_next.tar.gz') as archive, tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    for name in ('RunoutRows.h','Types.h','convert.h'):
        data = archive.extractfile('mupen64plus_next/GLideN64/src/'+name)
        (work/name).write_bytes(data.read())
    src = r'''
#include <cassert>
#include <initializer_list>
#include <random>
#include "RunoutRows.h"
#include "convert.h"

int main() {
    using namespace runout;
    std::mt19937 random(123);
    uint64_t tmem[512];
    uint16_t actual[4098], expected[4098];
    for (auto &word:tmem) word=(uint64_t(random())<<32) | random();
    const auto *bytes=reinterpret_cast<const uint8_t*>(tmem);
    for (auto row:{Other,CI8,RGBA16,IA8}) {
        for (unsigned off=0;off<=512;++off) {
            for (unsigned width:{1,4,7,8,9,16,24,32,48,64,128,256,512,1024,2048,4096}) {
                for (int odd=0;odd<2;++odd) {
                    memset(expected,0x53,sizeof expected);
                    memcpy(actual,expected,sizeof actual);
                    bool can=row!=Other && width%8==0 && off*8+width*(row==RGBA16?2:1)<=4096;
                    assert(unpack(row,tmem,off,width,odd,actual+1)==can);
                    if (can) for (unsigned x=0;x<width;x++) {
                        if (row==RGBA16) {
                            uint16_t v;
                            memcpy(&v,bytes + 2*(((off<<2)+(x^(odd<<1)))&2047),2);
                            expected[x+1]=RGBA5551_RGBA5551(v);
                        } else {
                            auto v=bytes[((off<<3)+(x^(odd<<2)))&4095];
                            expected[x+1]=row==CI8 ? RGBA5551_RGBA5551(tmem[256+v]&65535) : IA44_RGBA4444(v);
                        }
                    }
                    // Includes both guard words and the unchanged fallback cases.
                    assert(!memcmp(actual,expected,sizeof actual));
                }
            }
        }
    }
}
'''
    compiler = shlex.split(os.environ.get('CXX','c++'))
    run = []
    if arm:
        compiler = [os.environ.get('CROSS_COMPILE','arm-linux-gnueabihf-')+'g++',
                    '-mcpu=cortex-a53','-mfpu=neon-vfpv4','-mfloat-abi=hard','-static-libstdc++','-static-libgcc']
        lib = os.environ['LIBROOT']
        run = [os.environ['QEMU_ARM'],'-L',lib,'-E',f'LD_LIBRARY_PATH={lib}/lib:{lib}/usr/lib']
    sp.run(compiler+['-std=c++17','-O3','-x','c++','-','-o','rows'],input=src,cwd=work,text=True,check=True)
    sp.run(run+['./rows'],cwd=work,check=True)
print('PASS N64 texture rows, palette and byte order, odd lines, tails and TMEM boundaries',
      '(ARM NEON)' if arm else '(host)')
