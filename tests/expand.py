"""Exercise the image's own ARM helper on sparse copies. No mounts or devices."""
from pathlib import Path
import hashlib
import json
import os
import struct
import subprocess as sp
import sys
import tempfile

MIB = 1024**2
START = 514*MIB
FAT = START + 16384
SECTORS = [0, START+6*512, START+7*512, START+512, START]


def read(path, offset, count=512):
    with path.open('rb') as f:
        f.seek(offset)
        return f.read(count)


def write(path, offset, chunk):
    with path.open('r+b') as f:
        f.seek(offset)
        f.write(chunk)


def digest(path, start, stop):
    with path.open('rb') as f:
        f.seek(start)
        h = hashlib.sha256()
        while start < stop:
            chunk = f.read(min(MIB, stop-start))
            assert chunk
            h.update(chunk)
            start += len(chunk)
        return h.digest()


def test(image, work):
    assert image.is_file() and image.stat().st_size == 1540*MIB
    card, marker, helper = work/'card', work/'pending', work/'first-boot'
    for file, name in [(marker, 'expand.pending'), (helper, 'first-boot')]:
        file.write_bytes(sp.check_output(['debugfs','-R','cat /'+name,
                                         f'{image}?offset={2*MIB}'], stderr=sp.PIPE))
    helper.chmod(0o700)
    root = Path(os.environ['LIBROOT']).resolve()
    command = [os.environ['QEMU_ARM'], '-L', root, '-E',
               f'LD_LIBRARY_PATH={root}/lib:{root}/usr/lib', helper, '--simulate', card, marker]

    def run():
        sp.run(command, check=True, timeout=90)

    def copy():
        sp.run(['cp','--sparse=always',image,card], check=True)

    def resize(size):
        with card.open('r+b') as f:
            f.truncate(size)

    def metadata():
        return [read(card, off) for off in SECTORS]

    def reject():
        before = metadata()
        result = sp.run(command,capture_output=True,timeout=30)
        assert result.returncode==1 and result.stderr and before==metadata(), result

    copy()
    drive = f'{card}@@{START}'
    # A deterministic dummy file, never a real game.
    payload = work/'dummy'
    payload.write_bytes(bytes(range(256))*4096)
    name = '::/n64/Mario Kart 64/mk64.z64'
    sp.run(['mcopy','-i',drive,payload,name],check=True)
    tiny = card.stat().st_size
    pristine = metadata()
    protected = digest(card,512,START), digest(card,FAT,tiny)
    for capacity in (2_000_000_000, 4_000_000_000, 8_000_000_000, 16_000_000_000,
                     32_000_000_000, 64_000_000_000, 128_000_000_000, 256_000_000_000, 512<<30):
        for off, sector in zip(SECTORS,pristine):
            write(card,off,sector)
        resize(capacity)
        run()
        grown = metadata()
        table = json.loads(sp.check_output(['sfdisk','-J',card]))['partitiontable']
        fat, ext, system = table['partitions']
        assert fat['start']*512==START and (fat['start']+fat['size'])*512==capacity
        assert ext['start']==2048 and system['start']==4096 and system['size']==512*2048
        assert grown[1]==grown[-1] and grown[2]==grown[3]
        assert struct.unpack_from('<I',grown[-1],32)[0]==fat['size']
        assert sp.check_output(['mtype','-i',drive,name])==payload.read_bytes()
        run()
        assert metadata()==grown
        if capacity in (2_000_000_000,32_000_000_000,512<<30):
            volume = work/'fat'
            sp.run(['dd',f'if={card}',f'of={volume}','bs=1M','skip=514','count=1026',
                    'conv=sparse','status=none'],check=True)
            with volume.open('r+b') as f:
                f.truncate(capacity-START)
            sp.run(['fsck.fat','-n',volume],check=True)
            assert protected==(digest(card,512,START),digest(card,FAT,tiny))
        print('PASS expansion, content and repeat boot at',capacity,'bytes',flush=True)

    # Recreate every interruption boundary before testing a write that
    # cannot fit on the original filesystem.
    resize(2_000_000_000)
    for off, sector in zip(SECTORS,pristine):
        write(card,off,sector)
    run()
    grown = metadata()
    for completed in range(1,len(SECTORS)):
        for off, sector in zip(SECTORS[completed:],pristine[completed:]):
            write(card,off,sector)
        run()
        assert metadata()==grown
    print('PASS retry after each completed metadata sector')
    with payload.open('r+b') as f:
        f.truncate(520*MIB)
        f.seek(-8,2)
        f.write(b'END TEST')
    sp.run(['mcopy','-i',drive,payload,'::/big.test'],check=True)
    assert card.stat().st_size==2_000_000_000
    with sp.Popen(['mtype','-i',drive,'::/big.test'],stdout=sp.PIPE) as proc:
        assert hashlib.file_digest(proc.stdout,'sha256').digest()==digest(payload,0,520*MIB)
        assert proc.wait()==0
    print('PASS write and read past the original end')

    copy()
    resize(1540*MIB-512)
    reject()
    resize((512<<30)+512)
    reject()
    resize(8_000_000_000)
    for off in (440,478,MIB+454,START+28,START+6*512+36,START+512,FAT+4,FAT+1000000):
        old=read(card,off,1)
        write(card,off,bytes([old[0]^1]))
        reject()
        write(card,off,old)
    for off in [FAT,FAT+256*MIB]:
        write(card,off+1000000,b'\x01')
    reject()
    print('PASS invalid sizes, changed layout, boot records, FAT mismatch and nonzero reserve')


if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir='build') as tmp:
        test(Path(sys.argv[1]),Path(tmp).resolve())
