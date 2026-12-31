"""The selector and unattended demo must agree about who owns the launch."""
from pathlib import Path
import os
import shlex
import subprocess as sp
import tempfile

with tempfile.TemporaryDirectory() as d:
    exe = Path(d)/'gate'
    sp.run([*shlex.split(os.environ.get('CXX','c++')), '-std=c++17','-Isrc','-x','c++','-','-o',exe],
           check=True,text=True,input=r'''
#include "grid.hpp"
#include <initializer_list>
#include <cassert>
using namespace grid;
int main(){
 Gate held{false,false,true};
 for(auto c:{None,TakeOver,Confirm,None,Release,TakeOver,None})
  assert(held.tick(c,600000)==Waiting);
 assert(held.tick(Confirm,700000)==Waiting);
 assert(held.tick(Release,700100)==Play);
 Gate back{false,true,true};
 assert(back.tick(Cancel,1)==Waiting);
 assert(back.tick(BackRelease,50)==Browse);
 Gate demo{true,true,true};
 for(int ms=0;ms<5000;++ms)assert(demo.tick(None,ms)==Waiting);
 assert(demo.tick(None,5000)==Demo);
 for(auto c:{Confirm,Cancel,TakeOver}){
  Gate manual{true,true,true};
  assert(manual.tick(c,12)==Play && !manual.automatic);
 }
}
''')
    sp.run([exe],check=True)
print('PASS manual wait, held Start, fresh press, Back, unattended launch and takeover')
