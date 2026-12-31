"""Exercise every guide with placeholders, then simulate player edits on a copy."""
import json
from pathlib import Path
import shlex
import shutil
import subprocess as sp
import tempfile

data = Path('SYSTEM/sdl/controls.json')
doc = json.loads(data.read_text())
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for folder in ('ControlRemaps', 'GameOverrides'):
        shutil.copytree(Path('GAMES')/folder, root/folder)
    shutil.copy('GAMES/games.json', root)
    keys = set()
    for line in Path('GAMES/copy-games.sh').read_text().splitlines():
        if not line.strip().startswith('copy '):
            continue
        _, name, folder, *rename = shlex.split(line)
        if folder == 'bios' or folder.startswith('samples/'):
            continue
        f = root/folder/(rename[0] if rename else name)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.touch()
        keys.add(folder.split('/')[0]+'/'+f.name.lower())
    assert keys == set(doc['games'])
    assert {v['profile'] for v in doc['games'].values()} == set(doc['profiles'])

    def guides(table=data):
        rows = sp.check_output(['build/selector', '--guides', root, table], text=True)
        return {k: (matched,actions,tip) for k,matched,actions,tip in map(json.loads,rows.splitlines())}

    result = guides()
    assert len(result) == len(keys)
    for name,(match,actions,tip) in result.items():
        assert match and len(actions)==9 and actions[0]=='Steer', name
        assert max(map(len,actions))<=24 and len(tip)<72, name
    assert result['Crazy Taxi'][1][3:6] == ['Drive','Reverse','Next pause option']
    assert result['Jambo! Safari (NAOMI)'][1][3:5] == ['Throw rope','Reel in']
    assert result['South Park Rally'][1][5:8] == ['Use pickup','Throw race item','Cycle pickups']
    assert result['Pole Position'][1][3:5] == ['Low gear','High gear']
    assert result['Gran Turismo'][1][6] == 'Hold to reverse'
    assert result['Ridge Racer'][1][1:3] == ['neGcon I','neGcon II']
    for title in ['Extreme-G','Extreme-G XG2','Road Rash 64','South Park Rally (N64)',
                  'Road and Track Presents - The Need for Speed','Chocobo Racing']:
        assert result[title][1][1:3]==['Accelerate','Brake'], title
    assert result['South Park Rally (N64)'][1][6]=='Reverse'
    assert result['Road Rash 64'][1][5]=='Wheelie'
    assert result['Chocobo Racing'][1][7]=='Brake / confirm'
    _, actions, hint = result['Road and Track Presents - The Need for Speed']
    assert actions[6:8] == ['Downshift / reverse', 'Upshift / drive']
    assert 'right orange' in hint
    assert all(1970<=item['year']<=2026 for item in doc['games'].values())
    print('PASS',len(result),'cabinet guides match the packaged controller presets')

    file = root/'ControlRemaps/FlycastLite/jambo.rmp'
    original = file.read_text()
    file.write_text(original.replace('btn_a = "0"', 'btn_a = "8"'))
    edited = guides()
    assert not edited['Jambo! Safari (NAOMI)'][0]
    assert edited['Jambo! Safari (NAOMI)'][1][7]=='A'
    assert [k for k in edited if edited[k]!=result[k]]==['Jambo! Safari (NAOMI)']
    file.write_text(original+'\ninput_remap_port_p1 = "2"\n')
    assert not guides()['Jambo! Safari (NAOMI)'][0]
    file.write_text(original)
    (root/'GameOverrides/FlycastLite/jambo.cfg').write_text('input_player1_a_btn = "2"\n')
    assert not guides()['Jambo! Safari (NAOMI)'][0]
    broken = root/'broken'
    broken.write_text('{bad')
    assert not any(v[0] for v in guides(broken).values())
    assert not any(v[0] for v in guides(root/'absent').values())
    print('PASS changed mappings, overrides and missing or malformed guide data')
