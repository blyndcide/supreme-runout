"""Check the Flycast ARM code buffers without a game, GPU or firmware."""
import struct
from pathlib import Path
import tarfile

data = Path('runtime/flycast-lite/flycast_libretro.so').read_bytes()
assert data[:6] == b'\x7fELF\x01\x01'
ty,arch,_,_,ph,sh,flags,_,phlen,phnum,shlen,shnum,strings = struct.unpack_from('<HHIIIIIHHHHHH',data,16)
assert (ty,arch,flags)==(3,40,0x05000400)
sections = [struct.unpack_from('<10I',data,sh+i*shlen) for i in range(shnum)]
offset = sections[strings][4]
named = {data[offset+s[0]:].split(b'\0',1)[0]:s for s in sections}
_,kind,attrs,addr,_,length,_,_,align,_ = named[b'.runout_jit']
assert kind==8 and attrs==3 and addr%4096==0 and align>=4096  # NOBITS, allocated + writable
assert length==18*1024*1024+2*4096 and addr+length+8 < 32*1024*1024
assert named[b'.bss'][3]>=addr+length
headers = [struct.unpack_from('<8I',data,ph+i*phlen) for i in range(phnum)]
loads = [h for h in headers if h[0]==1]
assert all(h[6]&3!=3 for h in loads)
assert any(h[0]==0x6474e551 and h[6]&1==0 for h in headers)  # GNU_STACK
assert any(h[6]==6 and h[2]+h[4]<=addr and addr+length<=h[2]+h[5] for h in loads)
with tarfile.open('sources/flycast.tar.gz') as archive:
    backend=archive.extractfile('flycast/core/rec-ARM/rec_arm.cpp').read().decode()
    assert 'compileScratch.swap(block->oplist)' in backend
    assert backend.index('helperStart = EMIT_GET_PTR()') < backend.index('CacheFlush(helperStart, EMIT_GET_PTR())')
    assert 'NOLOAD' in archive.extractfile('flycast/runout-jit.ld').read().decode()
print('PASS Flycast ARM heap reuse, demand-paged code buffers, branch reach and initial permissions')
