import json,pathlib,tempfile,subprocess
P=pathlib.Path
exe=P('build/selector').resolve()
with tempfile.TemporaryDirectory() as tmp:
 root=P(tmp); order=root/'games.json'
 def add(name):
  f=root/name;f.parent.mkdir(parents=True,exist_ok=True);f.touch();return f
 def scan():
  rows=[l.split('|') for l in subprocess.check_output([exe,'--list',root],text=True).splitlines()]
  assert [l[1] for l in rows[-2:]]==['retroarch','stock'];return rows[:-2]
 def titles():return [l[0] for l in scan()]
 def navigate(start,keys):
  return int(subprocess.check_output([exe,'--navigate',root,str(start),keys]))
 def status():return subprocess.check_output([exe,'--status',root],text=True).strip()
 order.write_text(json.dumps({'Pole Position':{'rom':'polepos.zip'}}))
 add('mame2003/Pole Position/cover.jpg');add('mame2003/Pole Position/notes.txt')
 assert status().startswith('No games found'),status()
 assert navigate(0,'UDR')==1  # System is usable with no games.
 other=add('n64/Mario Kart 64/mk64.z64')
 assert navigate(0,'LRR')==0 and navigate(0,'D')==1
 assert not status(),status()
 wrong=add('mame2003/Pole Position/other.ZIP')
 assert status()=='Check ROM filename: Pole Position',status()
 right=add('mame2003/Pole Position/POLEPOS.ZIP')
 assert not status() and 'Pole Position' in titles()
 other.unlink();wrong.unlink();right.unlink();order.unlink()
 print('PASS cover-only folders, wrong ROM warning and correct override')
 for f in ['dreamcast/Taxi/Taxi.CHD','n64/alpha/mk64.z64','ps1/Cars/cover.jpg','ps1/Cars/.hidden.chd','unknown/Z/rom.zip','psp/Try/readme.txt','n64/.private/r.z64','n64/notgame.zip','ps1/Disc/Track 1.bin','ps1/Disc/Disc.cue']:add(f)
 assert titles()==['Taxi','alpha','Disc'],titles()
 order.write_text(json.dumps({'Taxi':{},'Gone':{},'Disc':{}}));assert titles()==['Taxi','alpha','Disc']
 add('psp/Bravo/test.cso');assert titles()==['Taxi','alpha','Disc','Bravo']
 add('dreamcast/Taxi/cover.png');add('dreamcast/Taxi/cover.jpg');assert scan()[0][4].endswith('cover.jpg')
 add('ps1/Taxi/Taxi.PBP');assert titles()==['Taxi','alpha','Disc','Taxi','Bravo'];assert scan()[3][1]=='pcsx_rearmed'
 order.write_text('{bad');assert titles()==['Taxi','alpha','Disc','Taxi','Bravo']
 add('ps1/Disc/All.m3u');assert scan()[2][3].endswith('All.m3u')
 add('ps1/Link/other.chd').unlink();(root/'ps1/Link/other.chd').symlink_to(root/'dreamcast/Taxi/Taxi.CHD');assert len(scan())==5
 print('PASS discovery, ordering, missing/invalid JSON, duplicate names, covers, playlists and filtering')
 add('mame2003/Race/aaa.zip');add('mame2003/Race/target.ZIP')
 def pick(name):order.write_text(json.dumps({'Taxi':{},'Race':{'rom':name},'alpha':{}}))
 pick('target.zip'); assert scan()[1][3]=='mame2003/Race/target.ZIP',scan()
 for bad in ['missing.zip','../aaa.zip','/aaa.zip','cover.jpg','']:
  pick(bad); assert 'Race' not in titles()
 order.unlink(); assert 'Race' not in titles()
 add('mame2003/Race/Race.zip');assert 'Race' in titles()
 print('PASS explicit filename, missing file, path rejection and ambiguous arcade sets')

 add('fbneo/zebra/z.zip');add('fbneo/Alpha/a.zip');add('n64/Beta/b.n64')
 order.write_text(json.dumps({'zebra':{},'Beta':{},'Disc':{}}))
 assert titles()==['Alpha','zebra','Taxi','Race','alpha','Beta','Disc','Taxi','Bravo'],titles()
 assert list(dict.fromkeys(r[1] for r in scan()))==[
     'fbneo','flycast-lite','mame2003','mupen64plus_next','pcsx_rearmed','ppsspp']
 print('PASS alphabetical cores and case-insensitive game order independent of games.json')
 assert navigate(0,'L')==1 and navigate(1,'R')==0
 assert navigate(0,'U')==9 and navigate(10,'D')==0
 assert navigate(0,'RDLLU')==1  # Return to the last title within a core.
 assert navigate(7,'')==7 and navigate(7,'L')==6
 assert navigate(0,'DDDDDD')==9
 print('PASS shifter and wheel navigation, wraparound, selection memory and System')
