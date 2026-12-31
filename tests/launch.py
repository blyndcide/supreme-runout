import tempfile,pathlib,subprocess,os
p=pathlib.Path
assert p('SYSTEM/sdl/run.sh').is_file(), 'new launcher missing'
with tempfile.TemporaryDirectory() as d:
 root=p(d);(root/'roms/dreamcast/Taxi').mkdir(parents=True);(root/'flycast-lite/system/dc').mkdir(parents=True);(root/'flycast-lite/system/dc/dc_boot.bin').touch()
 (root/'flycast-lite/flycast_libretro.so').touch();(root/'flycast-lite/lite.cfg').touch();(root/'cores').mkdir();(root/'cores/flycast_libretro.so').touch()
 ra=root/'retroarch';ra.write_text("#!/bin/sh\nprintf '%s\\n' \"$@\"\n");ra.chmod(0o755)
 rom="dreamcast/Taxi/Taxi's $1.chd";(root/'roms'/rom).touch()
 def check(core,res):return subprocess.check_output(['sh','SYSTEM/sdl/run.sh',core,res,rom],env=dict(os.environ,TEST_ROOT=d),text=True).splitlines()
 assert check('flycast-lite','native')[-3:]==['-L',d+'/flycast-lite/flycast_libretro.so',d+'/roms/'+rom]
 assert subprocess.run(['sh','SYSTEM/sdl/run.sh','flycast','native',rom],env=dict(os.environ,TEST_ROOT=d)).returncode==2
 (root/'roms/bios').mkdir(parents=True)
 (root/'system/dc').mkdir(parents=True)
 (root/'flycast-lite/system/dc/dc_boot.bin').unlink()
 assert check('flycast-lite','native')[-2]==d+'/flycast-lite/flycast_libretro.so', 'Lite without BIOS'
 (root/'roms/bios/dc_boot.bin').write_bytes(bytes(2097152))
 (root/'roms/bios/scph5501.bin').write_bytes(b'bad')
 subprocess.run(['sh','SYSTEM/sdl/bios.sh',d],check=True)
 assert (root/'flycast-lite/system/dc/dc_boot.bin').stat().st_size==2097152
 assert not (root/'system/scph5501.bin').exists()
 # BIOS files supplied on a later boot are imported without resetting flash.
 (root/'roms/bios/scph5501.bin').write_bytes(bytes(524288))
 (root/'roms/bios/dc_flash.bin').write_bytes(bytes(131072))
 subprocess.run(['sh','SYSTEM/sdl/bios.sh',d],check=True)
 assert (root/'system/scph5501.bin').stat().st_size==524288
 flash=root/'flycast-lite/system/dc/dc_flash.bin'
 assert flash.stat().st_size==131072
 flash.write_bytes(b'x'*131072)
 subprocess.run(['sh','SYSTEM/sdl/bios.sh',d],check=True)
 assert flash.read_bytes()==b'x'*131072
 print('PASS late BIOS import and flash preservation')
 samples=root/'system/mame2003/samples/polepos'
 assert not samples.exists()
 sounds=root/'roms/samples/polepos'
 sounds.mkdir(parents=True)
 for wav in ('pp2_17.wav','pp2_18.wav'):
  (sounds/wav).write_text(wav)
 subprocess.run(['sh','SYSTEM/sdl/bios.sh',d],check=True)
 for wav in ('pp2_17.wav','pp2_18.wav'):
  assert (samples/wav).samefile(sounds/wav)
 (samples/'pp2_17.wav').unlink()
 (samples/'pp2_17.wav').write_text('custom')
 subprocess.run(['sh','SYSTEM/sdl/bios.sh',d],check=True)
 assert (samples/'pp2_17.wav').read_text()=='custom'
 assert (samples/'pp2_18.wav').samefile(sounds/'pp2_18.wav')
 print('PASS shared MAME sample links, repeat boot and existing samples')
 assert '--appendconfig' in check('flycast-lite','low');assert check('retroarch','native')==['--config',d+'/retroarch.cfg']
 print('PASS launch, quoted path, Lite with and without BIOS, low, RetroArch')
