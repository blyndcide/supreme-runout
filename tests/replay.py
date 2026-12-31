"""Optional private ARM replay. Run only on an isolated copy of a populated GAMES tree."""
import argparse
import concurrent.futures
import csv
import os
from pathlib import Path
import resource
import shutil
import subprocess as sp
import tarfile

repo = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('games', type=Path)
parser.add_argument('results', type=Path)
parser.add_argument('--frames', type=int, default=900)
parser.add_argument('--workers', type=int, default=4)
parser.add_argument('--stall-ms', type=int, choices=range(0,251), metavar='0-250', default=0)
parser.add_argument('--budget', action='store_true', help='use a temporary systemd user scope for each emulator')
parser.add_argument('--only', nargs='+')
args = parser.parse_args()
if args.frames<0 or args.frames>36000 or not 1<=args.workers<=16:
    parser.error('Invalid frame or worker count')
os.umask(0o077)
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
games = args.games.resolve()
out = args.results.resolve()
if out==games or out.is_relative_to(games):
    parser.error('Keep results outside the GAMES tree')
out.mkdir(parents=True, exist_ok=False)
lib = os.environ['LIBROOT']
arm = [os.environ['QEMU_ARM'], '-L', lib, '-E', f'LD_LIBRARY_PATH={lib}/lib:{lib}/usr/lib']
with tarfile.open(repo/'sources/mupen64plus_next.tar.gz') as archive:
    (out/'libretro.h').write_bytes(archive.extractfile('mupen64plus_next/libretro-common/include/libretro.h').read())
sp.run([os.environ.get('CROSS_COMPILE', 'arm-linux-gnueabihf-')+'gcc', '-O2', '-Wall',
        '-Wextra', '-I', out, repo/'tests/replay.c', '-ldl', '-o', out/'replay'], check=True)
rows = sp.check_output(arm+[repo/'runtime/sdl/menu', '--list', games], text=True).splitlines()
names = dict(fbneo='FinalBurn Neo', mame2003='MAME 2003 (0.78)', dreamcast='FlycastLite',
             n64='Mupen64Plus-Next', ps1='PCSX-ReARMed', psp='PPSSPP')


def run(item):
    i, line = item
    title, core, _, rom, art = line.split('|')
    platform = rom.split('/')[0]
    folder = names[platform]
    path = games/rom
    work = out/f'{i:03}'
    work.mkdir(exist_ok=True)
    system = work/'system'
    system.mkdir(exist_ok=True)
    if platform == 'dreamcast':
        (system/'dc').mkdir(exist_ok=True)
        for f in ('dc_boot.bin', 'dc_flash.bin', 'naomi.zip', 'awbios.zip'):
            if (games/'bios'/f).is_file():
                shutil.copyfile(games/'bios'/f, system/'dc'/f)
    if platform == 'ps1':
        for f in (games/'bios').glob('scph*.bin'):
            shutil.copyfile(f, system/f.name)
    if path.stem in ('polepos','polepos2') and (games/'samples/polepos').is_dir():
        shutil.copytree(games/'samples/polepos',system/'mame2003/samples/polepos',dirs_exist_ok=True)
    cfg = repo/'SYSTEM/config'/folder
    opt = cfg/(path.stem+'.opt')
    shutil.copyfile(opt if opt.exists() else cfg/(folder+'.opt'), work/'options')
    shared = (repo/'runtime/cores'/(core+'_libretro.so') if platform!='dreamcast'
              else repo/'runtime/flycast-lite/flycast_libretro.so')
    command = arm+[out/'replay',shared,path,str(args.frames),str(args.stall_ms)]
    if args.budget:
        command = ['systemd-run','--user','--scope','--quiet','-p','MemoryHigh=192M',
                   '-p','MemoryMax=256M','-p','MemorySwapMax=0',*command]
    env = dict(os.environ, HOME=str(work), RUNOUT_N64_GAME=path.name)
    try:
        p = sp.run(command,cwd=work,env=env,timeout=240,stdout=sp.PIPE,stderr=sp.STDOUT)
        (work/'output.log').write_bytes(p.stdout)
        metrics = next((s.split()[1:] for s in p.stdout.decode(errors='replace').splitlines()
                        if s.startswith('RUNOUT ')), [])
        status = f'error {p.returncode}'
        if p.returncode == 0 and len(metrics)==14:
            status = 'load only' if metrics[7]=='1' or not args.frames else (
                'video' if int(metrics[1]) else 'no picture')
    except sp.TimeoutExpired:
        status, metrics = 'timeout', []
    print(i, title, status, flush=True)
    return [i,title,platform,status,*metrics]


with concurrent.futures.ThreadPoolExecutor(args.workers) as pool, (out/'results.csv').open('w') as f:
    writer = csv.writer(f)
    writer.writerow('index,title,platform,result,steps,draws,audio_frames,host_peak_kib,latency_request_ms,worst_host_us,host_over_16ms,hardware,stalls,low_buffer_reports,duplicates,audio_fingerprint,video_fingerprint,host_us'.split(','))
    failures = 0
    for row in pool.map(run, ((i,l) for i,l in enumerate(rows) if l.split('|')[3] and
                              (not args.only or str(i) in args.only))):
        if row[3] not in ('load only','video'):
            failures += 1
        writer.writerow(row)
        f.flush()
if failures:
    raise SystemExit(f"{failures} games need review")
