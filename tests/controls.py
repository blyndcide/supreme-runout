"""Exercise every guide with placeholders, then simulate player edits on a copy."""
import json
from pathlib import Path
import shlex
import shutil
import subprocess as sp
import tempfile

data = Path('SYSTEM/sdl/controls.json')
doc = json.loads(data.read_text())


# RetroArch's menu checks the explicit hotkey binding before suppressing
# the normal Y action. In Port 1 Controls that action clears the selected row.
def binding(path, key):
    prefix = key + ' = '
    values = [line[len(prefix):] for line in Path(path).read_text().splitlines()
              if line.startswith(prefix)]
    assert len(values) == 1, (path, key)
    return values[0]


pad = 'SYSTEM/autoconfig/udev/bte_controller.cfg'
music = binding(pad, 'input_y_btn')
assert binding(pad, 'input_enable_hotkey_btn') == music == '"2"'
assert binding('SYSTEM/retroarch.cfg', 'input_enable_hotkey_btn') == music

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
        assert match and len(actions)==9 and actions[0] in ('Steer', 'Steer / browse menus'), name
        assert max(map(len,actions))<=24 and len(tip)<72, name
    assert result['Crazy Taxi'][1][3:6] == ['Drive','Reverse','Next pause option']
    assert result['Crazy Taxi'][1][6:8] == ['Drive / B','Reverse / A']
    assert 'right orange (A)' in result['Crazy Taxi'][2]
    # Exotica defaults to as many players as there are connected N64 pads.
    # Leave only the cabinet wheel connected so Start and gas reach a race.
    exotica = root/'ControlRemaps/Mupen64Plus-Next/crusnext.rmp'
    devices = dict(line.split(' = ') for line in exotica.read_text().splitlines()
                   if line.startswith('input_libretro_device_'))
    assert [devices[f'input_libretro_device_p{i}'] for i in range(1, 5)] == ['"1"', '"0"', '"0"', '"0"']
    _, actions, hint = result['Burnout Legends']
    assert actions[6:8] == ['Horn / siren (O)', 'Accelerate / confirm (X)']
    assert 'New Profile' in hint and 'left orange' in hint
    assert result['4 Wheel Thunder'][1][2] == 'Brake / reverse'
    assert result['Exhibition of Speed'][1][5:8] == ['Upshift','Change view','Downshift / confirm']
    assert result['POD Speedzone'][1][5:8] == ['Handbrake','Use power-up / back','Boost / confirm']
    assert result['Jambo! Safari (NAOMI)'][1][3:5] == ['Throw rope','Reel in']
    assert result['South Park Rally'][1][5:8] == ['Use pickup','Throw race item','Cycle pickups']
    assert result['Pole Position'][1][3:5] == ['Low gear','High gear']
    assert result['Gran Turismo'][1][6] == 'Hold to reverse'
    assert result['Ridge Racer'][1][1:3] == ['Accelerate','Brake']
    for title in ['Extreme-G','Extreme-G XG2','Road Rash 64','South Park Rally (N64)',
                  'Road and Track Presents - The Need for Speed','Chocobo Racing']:
        assert result[title][1][1:3]==['Accelerate','Brake'], title
    assert result['South Park Rally (N64)'][1][6]=='Reverse'
    assert result['Road Rash 64'][1][5]=='Wheelie'
    assert result['California Speed'][1][5] == 'Change view'
    assert doc['profiles']['n64-california-speed']['map'][5] == 9
    assert result['Chocobo Racing'][1][7]=='Brake / confirm'
    _, actions, hint = result['Road and Track Presents - The Need for Speed']
    assert actions[6:8] == ['Downshift / reverse', 'Upshift / drive']
    assert 'right orange' in hint
    for title in ['Test Drive 6 (PS1)', 'TNN Motorsports HardCore TR']:
        assert result[title][1][1:3] == ['Accelerate', 'Brake / reverse']
    for profile in ['ps1-test-drive-6', 'ps1-tnn-motorsports-hardcore-tr',
                    'ps1-hot-wheels-turbo-racing', 'ps1-nascar-98']:
        assert doc['profiles'][profile]['map'][:3] == [517, 23, 22]
    assert result['NASCAR 98'][1][5] == 'Change view'
    assert result['Hot Wheels Turbo Racing'][1][5] == 'Turbo'
    assert result['Wipeout XL'][1][5:7] == ['Discard weapon', 'Change view / back']
    assert 'Destruction Derby' not in result and 'Destruction Derby Raw' in result
    assert 'Destruction Derby 64' in result
    assert 'Bomberman Fantasy Race' not in result
    assert sum(v[1][0] == 'Steer / browse menus' for v in result.values()) == 8
    assert 'fully' in result['Felony 11-79'][2] and 'fully' in hint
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
    wheel = root/'GameOverrides/PCSX-ReARMed/Felony 11-79 (USA).cfg'
    aliases = wheel.read_text()
    wheel.write_text(aliases.replace('"+0"', '"-0"'))
    assert not guides()['Felony 11-79'][0]
    wheel.unlink()
    assert guides()['Felony 11-79'][1][0] == 'Steer'
    assert 'fully' not in guides()['Felony 11-79'][2]
    wheel.write_text(aliases)
    broken = root/'broken'
    broken.write_text('{bad')
    assert not any(v[0] for v in guides(broken).values())
    assert not any(v[0] for v in guides(root/'absent').values())
    print('PASS changed mappings, overrides and missing or malformed guide data')

    # A user can add a folder, ROM and nothing else. Show the bindings
    # RetroArch actually loads without borrowing a driving action by title.
    extra = {
        'fbneo':     ('extra.zip', ['R2', 'L2', 'Up', 'Down', 'X', 'B', 'A']),
        'dreamcast': ('extra.zip', ['R2', 'L2', 'Up', 'Down', 'Y', 'A', 'B']),
        'mame2003':  ('extra.zip', ['R stick up + B', 'R stick left + Y', 'A', 'A', 'X', 'Select', 'A']),
        'n64':       ('extra.z64', ['B', 'Y', 'Up', 'Down', 'L2', 'Y', 'B']),
        'ps1':       ('extra.chd', ['B', 'Y', 'Up', 'Down', 'A', 'X', 'B']),
        'psp':       ('extra.iso', ['B', 'Y', 'Up', 'Down', 'R', 'A', 'B']),
    }
    for system, (rom, _) in extra.items():
        directory = root/system/('Added '+system)
        directory.mkdir(parents=True)
        (directory/rom).touch()
    result = guides()
    for system, (_, keys) in extra.items():
        match, actions, tip = result['Added '+system]
        assert not match and 'RetroPad' in tip
        assert actions == ['Left stick X', *keys, 'Start'], (system, actions)
    print('PASS games added without presets or artwork on all six cores')

    # Our RetroArch uses the ROM stem for content remaps, even when the
    # folder name has a preset of its own. A partial file replaces the
    # shared one rather than inheriting the other buttons.
    maps = root/'ControlRemaps/PCSX-ReARMed'
    (maps/'Added ps1.rmp').write_text('input_player1_btn_r2 = "3"\n')
    assert guides()['Added ps1'] == result['Added ps1']
    remap = maps/'extra.rmp'
    remap.write_text('input_player1_btn_r2 = "11"\ninput_player1_btn_b = "-1"\n')
    custom = guides()['Added ps1']
    assert not custom[0] and custom[1][1:3] == ['R', 'L2'] and custom[1][6] == 'Unassigned'
    for invalid in ['input_player1_btn_a = "1"bad', 'input_player1_btn_a = "42"',
                    'input_player1_btn_up = "2"\ninput_player1_btn_up = "3"',
                    'input_player1_stk_l_x_plus = "19"', 'input_libretro_device_p1 = "0"',
                    'input_remap_port_p1 = "1"', '#include "unknown.rmp"', 'x'*65537]:
        remap.write_text(invalid+'\n')
        invalid_guide = guides()['Added ps1']
        assert not invalid_guide[0] and not any(invalid_guide[1]) and invalid_guide[2]
    (maps/'games').mkdir()
    path = root/'ps1/Added ps1/extra.chd'
    for stem in ['CUSTOM~1', 'PCSX-ReARMed']:
        path = path.rename(path.with_name(stem+'.chd'))
        assert guides()['Added ps1'] == result['Added ps1']
        (maps/'games'/(stem+'.rmp')).write_text('input_player1_btn_r2 = "3"\n')
        assert guides()['Added ps1'][1][1] == 'Start'
    print('PASS partial saves, unassigned buttons, invalid files and reserved game names')
