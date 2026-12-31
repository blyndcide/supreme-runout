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
        assert match and len(actions)==10 and actions[0] in ('Steer', 'Steer / browse menus'), name
        assert max(map(len,actions))<=24 and len(tip)<72, name
    # Repeats are opt-in. Compare the physical slots and effective signal.
    # In neGcon mode, 0 and 13 both send I, while 1 and 12 both send II.
    expected_pairs = {
        'orunners': {('brake', 'right', 12)},
        'n64-monaco-grand-prix': {('gas', 'right', 0), ('brake', 'left', 1)},
        'n64-mrc-multi-racing-championship': {('gas', 'right', 0), ('brake', 'left', 1)},
        'n64-wave-race-64': {('brake', 'left', 1)},
        'ps1-gran-turismo-2-arcade-mode': {('gas', 'right', 0)},
        'ps1-nascar-rumble': {('down', 'right', 13)},
        'ps1-ridge-racer': {('gas', 'right', 13), ('brake', 'red', 12)},
        'ps1-rush-hour': {('gas', 'right', 13)},
    }
    slots = ('gas', 'brake', 'up', 'down', 'red', 'left', 'right', 'start')
    assert expected_pairs.keys() <= doc['profiles'].keys()
    for name, profile in doc['profiles'].items():
        device, *buttons = profile['map']
        assert len(buttons) == len(slots) and buttons[-1] == 3, name
        music = profile.get('music')
        if music:
            assert 0 <= music['id'] < 16 and music['action'], name
        buttons.append(music['id'] if music else -1)
        aliases = {0: 13, 1: 12} if device == 773 else {}
        used, repeats = {}, set()
        for slot, button in zip((*slots, 'music'), buttons):
            if button < 0:
                continue
            button = aliases.get(button, button)
            if button in used:
                repeats.add((used[button], slot, button))
            used[button] = slot
        assert repeats == expected_pairs.get(name, set()), (name, repeats)
        labels = [label for label in profile['actions'][4:7] if label]
        assert len(set(labels)) == len(labels), (name, labels)
    print('PASS only documented shared controls, including neGcon aliases')
    # The OutRun kit uses A for right orange and B for left orange.
    # Check both the rendered actions and the actual lever/button signals.
    for title, expected in {
        'Road Rash 64': ['Kick', 'Punch / weapon attack', 'Wheelie / confirm', 'Menu up', 'Menu down'],
        'Mario Kart 64': ['Hop / drift', 'Use item', 'Camera zoom', 'Stick up', 'Stick down'],
        'Diddy Kong Racing': ['Drift / hop', 'Use weapon / horn', 'Change view', 'Stick up', 'Stick down'],
        'Wipeout 64': ['Left air brake', 'Right air brake', 'Drop weapon', 'Menu up', 'Menu down'],
        'Crazy Taxi': ['Reverse / confirm', 'Drive / back', '', 'Menu up', 'Menu down'],
        'South Park Rally': ['Cycle pickups', 'Use pickup', 'Throw race item', 'Menu up', 'Menu down'],
        'POD Speedzone': ['Use power-up / back', 'Boost / confirm', 'Handbrake', 'Menu up', 'Menu down'],
        'Exhibition of Speed': ['Downshift / confirm', 'Upshift', '', 'Menu up', 'Menu down'],
        'CTR - Crash Team Racing': ['Hop / drift (R1)', 'Use weapon or power-up', 'Menu up',
                                    'Hop / drift (L1)', 'Reverse / menu down'],
    }.items():
        assert result[title][1][3:8] == expected, title
    assert 'Push up to confirm' in result['Crazy Taxi'][2]
    assert result['Crazy Taxi (NAOMI)'][1][3:5] == ['Drive', 'Reverse']
    assert result['Wipeout 64'][1][2] == 'Fire weapon / back'
    assert result['Chocobo Racing'][1][5:8] == ['Reverse', 'Use ability', 'Use magic stone']
    for title in ('4 Wheel Thunder', 'Hydro Thunder', 'Re-Volt (Dreamcast)'):
        assert 'confirm' in result[title][1][4], title
    for title in ('Full Throttle', 'Super Chase - Criminal Termination', 'Chase H.Q',
                  'Faster Than Speed (Atomiswave)', 'Destruction Derby Raw'):
        assert result[title][1][7] in ('Nitro', 'Turbo', 'Boost', 'Nitro boost'), title
    assert result['Big Run'][1][7] == 'Horn'
    assert result['Super Hang-On'][1][4] == 'Turbo'
    assert result['OutRunners (World)'][1][7] == 'Brake'
    # Exotica defaults to as many players as there are connected N64 pads.
    # Leave only the cabinet wheel connected so Start and gas reach a race.
    exotica = root/'ControlRemaps/Mupen64Plus-Next/crusnext.rmp'
    devices = dict(line.split(' = ') for line in exotica.read_text().splitlines()
                   if line.startswith('input_libretro_device_'))
    assert [devices[f'input_libretro_device_p{i}'] for i in range(1, 5)] == ['"1"', '"0"', '"0"', '"0"']
    _, actions, hint = result['Burnout Legends']
    assert actions[6:8] == ['Horn / siren (O)', 'Look back']
    assert actions[9] == 'Camera / Crashbreaker'
    assert 'New Profile' in hint and 'left orange' in hint
    assert result['4 Wheel Thunder'][1][2] == 'Brake / reverse'
    assert result['Jambo! Safari (NAOMI)'][1][3:5] == ['Throw rope','Reel in']
    assert result['Pole Position'][1][3:5] == ['Low gear','High gear']
    assert result['Gran Turismo'][1][6] == 'Hold to reverse'
    assert result['Ridge Racer'][1][1:3] == ['Gas / confirm', 'Brake / back']
    assert result['South Park Rally (N64)'][1][5:8] == ['Use pickup', 'Reverse / back', 'Cycle pickups']
    assert result['California Speed'][1][5] == 'Change view'
    # Gas, brake, lever up/down, red, left orange, right orange.
    for name, expected in {
        'n64-road-rash-64': (12, 1, 10, 11, 0, 4, 5),
        'n64-extreme-g': (12, 1, 4, 5, 0, 11, 8),
        'n64-extreme-g-xg2': (12, 1, 4, 5, 0, 11, 8),
        'n64-california-speed': (0, 1, 19, 18, 9, 12, 13),
        'n64-south-park-rally': (0, 13, 4, 5, 12, 1, 8),
        'n64-mario-kart-64': (0, 1, 13, 12, 9, 19, 18),
        'n64-diddy-kong-racing': (0, 1, 13, 12, 9, 19, 18),
        'n64-wipeout-64': (0, 1, 12, 13, 8, 4, 5),
        'n64-lego-racers': (0, 1, 13, 12, 11, 4, 5),
        'n64-ridge-racer-64': (0, 1, 2, 13, 9, 4, 5),
        'ps1-chocobo-racing': (1, 0, 4, 5, 9, 10, 11),
        'ps1-ctr-crash-team-racing': (0, 1, 11, 8, 4, 10, 5),
        'ps1-firebugs': (0, 1, 4, 5, 10, 9, 11),
        'ps1-lego-racers': (0, 1, 4, 5, 10, 9, 11),
        'ps1-rollcage': (0, 1, 4, 5, 10, 9, 11),
        'ps1-rollcage-stage-ii': (0, 1, 10, 11, 8, 4, 5),
        'ps1-nascar-rumble': (0, 1, 4, 13, 10, 11, 13),
        'ps1-road-and-track-presents-the-need-for-speed': (12, 13, 4, 5, 8, 10, 11),
        'psp-burnout-legends': (0, 1, 4, 5, 11, 8, 10),
        'dc-hydro-thunder': (13, 12, 8, 0, 9, 4, 5),
        'dc-toy-racer': (13, 12, 4, 5, 0, 8, 1),
        'dc-re-volt': (13, 12, 8, 0, 1, 4, 5),
        'spyhunt2': (-1, 9, 14, 15, 0, 2, 1),
    }.items():
        assert tuple(doc['profiles'][name]['map'][1:8]) == expected, name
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
    assert result['Wipeout XL'][1][5:8] == ['Fire weapon', 'Left air brake', 'Right air brake']
    assert 'Destruction Derby' not in result and 'Destruction Derby Raw' in result
    assert 'Destruction Derby 64' in result
    assert 'Bomberman Fantasy Race' not in result
    assert sum(v[1][0] == 'Steer / browse menus' for v in result.values()) == 8
    assert 'fully' in result['Felony 11-79'][2] and 'fully' in hint
    assert all(1970<=item['year']<=2026 for item in doc['games'].values())
    print('PASS',len(result),'cabinet guides match the packaged controller presets')

    gt2 = 'Gran Turismo 2 (Arcade Mode)'
    assert result[gt2][1][9] == 'Hold to reverse'
    assert result['Road Rash 64'][1][9] == ''
    assert result['Chocobo Racing'][1][9] == 'Cancel'
    assert result['S.C.A.R.S'][1][9] == 'Select weapon'
    music_file = root/'ControlRemaps/PCSX-ReARMed/Gran Turismo 2 (USA) (Arcade Mode) (v1.1).rmp'
    saved = music_file.read_text()
    music_file.write_text(saved.replace('btn_y = "9"', 'btn_y = "11"'))
    match, labels, tip = guides()[gt2]
    assert not match and labels[9] == 'R' and 'reverse' not in tip
    music_file.write_text(saved)
    print('PASS Music actions, hidden unused rows and player edits to Y')

    file = root/'ControlRemaps/FlycastLite/jambo.rmp'
    original = file.read_text()
    file.write_text(original.replace('btn_a = "-1"', 'btn_a = "8"'))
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
        'mame2003':  ('extra.zip', ['R stick up + B', 'R stick left + Y', 'Up', 'Down', 'X', 'Select', 'A']),
        'n64':       ('extra.z64', ['B', 'Y', 'Up', 'Down', 'L2', 'X', 'R2']),
        'ps1':       ('extra.chd', ['B', 'Y', 'Up', 'Down', 'A', 'X', 'R']),
        'psp':       ('extra.iso', ['B', 'Y', 'Up', 'Down', 'R', 'A', 'X']),
    }
    for system, (rom, _) in extra.items():
        directory = root/system/('Added '+system)
        directory.mkdir(parents=True)
        (directory/rom).touch()
    result = guides()
    for system, (_, keys) in extra.items():
        match, actions, tip = result['Added '+system]
        assert not match and 'RetroPad' in tip
        y = {'fbneo': 'Y', 'dreamcast': 'X', 'mame2003': 'L'}.get(system, 'Unassigned')
        assert actions == ['Left stick X', *keys, 'Start', y], (system, actions)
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
