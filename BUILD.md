# Building Supreme Runout

## Cabinet storage policy

**Supreme Runout must leave no persistent changes on the cabinet.** Keep all persistent data on the SD card under `/mnt`. Use RAM for temporary files. Never modify firmware, boot configuration, internal partitions, stock settings, scores or games. This applies to setup, normal play, diagnostics and recovery. Reject changes that trade this rule for performance.

Before writing anything, the startup script verifies that Linux identifies the device as SD and that its fifth partition is the only mount at or below `/mnt`. First boot also checks the device numbers, layout and expansion marker. If identification fails, stop without attempting repairs.

The only permitted change to an internal mount is temporarily unmounting the idle stock settings volume at `/game/docs` to free RAM. Leave it alone on an unfamiliar layout. Only restore a volume we unmounted, verify the restored mount before starting stock software, and never format it or change its contents. A cold boot recreates the stock mounts independently of the card.

Run `make test` and review persistent write destinations before shipping any storage or launcher change. Test mount failures using fixtures, never by damaging a cabinet's storage.

## Cabinet memory and shaders

The cabinet runs `sdcard_update.sh` directly. Its `#!/bin/busybox ash` line selects the cabinet's existing BusyBox shell for the startup script and menu loop. The stock `/game/start.sh` has no interpreter line, so the handoff explicitly uses the original `/bin/sh`. Both interpreters come from the stock firmware.

Set `TEST_CABINET_SHELL` to a command such as `/bin/busybox ash` to run the storage, setup notice and menu loop tests with ash. The default host test shell is `/bin/sh`.

The boot script configures 256 MiB logical LZ4 zRAM with swappiness 100. The root filesystem stays mounted.

Flycast Lite preloads the same 43 shaders for Dreamcast, NAOMI and Atomiswave. All 43 were compiled and verified on the cabinet’s Mali-G31. Each entry in `runout::pool` in `core/rend/gles/shader_profile.h` matches the corresponding `program-0.bin` through `program-42.bin` in `runtime/flycast-lite/shader-pool/`. Keep this order stable. Slots 40–42 cover effects used by Sonic R and F355.

The pool is read-only. Flycast ignores legacy `*-v2.keys` files and never saves shader discoveries or binaries. It compiles missing or incompatible programs in memory at startup. Faster Than Speed also compiles six known race effects in RAM during warmup. An effect outside the fixed set can still require compilation in memory during play.

Faster Than Speed and Maximum Speed use the same sparse ZIP loader as NAOMI Crazy Taxi and Jambo! Safari. The loader maps repeated 64 KiB blocks of erased flash to one private copy-on-write backing block. The original cartridge addresses and contents are preserved.

Two presets also let Linux reclaim cartridge pages under memory pressure. Crazy Taxi uses `taxi-boot.v1` and `taxi-cold.v1`. Faster Than Speed uses `ftspeed-boot.v1` for up to 32 MiB of data from offsets 16 through 48 MiB (end exclusive). All three files live in `/mnt/flycast-lite/` on the SD card. Creating a file takes extra time on the first launch. On later launches the loader checks every byte against the current ZIP before mapping it. If the cache cannot be created or verified, the loader keeps the data in RAM.

These files contain data from the owner's game. Keep them private and out of distributed images. They can be regenerated from the ZIP. The 43 shared shaders remain read-only.

The Flycast Lite `auto` frame skipping setting uses RetroArch audio feedback. Below 33% full or on an underrun warning, the GLES renderer can omit one display frame. It never skips two consecutive display frames or a render-to-texture pass. If feedback is unavailable it draws normally. The `4wheelthunder`, `f1wrld`, `f355`, `ftspeed`, `sprally` and `tokyo2` presets enable this setting and request 96 ms of audio buffering. Hydro Thunder keeps its normal frame pacing and uses per-triangle transparency sorting.

In threaded mode, Toy Racer (`MK-5114950`) draws the bottom strip first and Vanishing Point (`T-8110N`) draws the menu banner first. Flycast finishes the strip and frees the render queue before accepting the rest of the picture. Only the completed scene is presented. Full-screen passes and render-to-texture passes keep their original behavior.

On little-endian ARM with NEON, the planar YUV422 converter processes 16 pixels at a time when the input stride is a multiple of 16 and fits the texture. The output uses the existing RGBA layout and signed rounding. Other layouts use the original converter.

Keep the shader pool with the matching core. Never package cartridge caches, personal saves, BIOS files or desktop GL binaries. Update `runtime.sha256` after changing the runtime.

### Atomiswave controls

The image includes initial wheel and pedal settings for Faster Than Speed and Maximum Speed in `flycast-lite/saves/reicast/` on SYSTEM. Each game needs both `.zip.nvmem` and `.zip.nvmem2` under its original ZIP name. Flycast updates these files during play. Preserve existing files when updating a card.

The four files in `runtime/flycast-lite/saves/reicast/` came from fresh sessions with the wheel turned fully left and right, then each pedal pressed and released fully. The bookkeeping area was cleared before packaging. Keep the directory restricted to these four files and never import a player's save directory.

### Nintendo 64

With run-ahead off, the full RetroArch build releases its temporary cartridge buffer after the cabinet N64 core has loaded the game. This saves one ROM’s worth of memory while playing. RetroArch still keeps the buffer for explicit core requests and launches with run-ahead enabled. This hardware renderer cannot use a second run-ahead instance. If run-ahead is turned on mid-game, RetroArch can use its single-instance fallback.

Every N64 launch sets `RUNOUT_N64_GAME` to the ROM filename, including user-added games. Mupen64Plus-Next borrows the frontend ROM buffer until `ROM_OPEN` finishes copying it. It relies on zero-filled device memory on first startup and clears the device on subsequent startups in the same process.

GLideN64 avoids redundant texture selections. With framebuffer emulation off, it also skips unused texture bindings and discards clearly back-facing triangles before submission. For F3D, F3DEX and F3DEX2, it can group consecutive triangle commands that share a primitive color. Lighting, vertex shading, coverage and changes of render state prevent this extra batching. California Speed keeps accurate texture coordinates to preserve the logo and race timer.

The launcher requests 96 ms of audio buffering through a temporary RetroArch config. With framebuffer emulation off, GLideN64 can skip a graphics task when RetroArch reports low audio. Emulation and audio continue. After a skip, it normally draws at least two graphics tasks. Cruis’n World can shorten this to one under repeated pressure during the first eight seconds of emulated time after a load. Without audio feedback it draws normally.

Each supplied N64 title has a fixed shader list in `runtime/system/Mupen64plus/shaders/`. The filename uses the ARM build’s `std::hash<std::string>` of the internal ROM title with trailing spaces removed. Cruis’n World, Cruis’n Exotica, Mario Kart 64 and Ridge Racer 64 ship with Mali-G31 binaries. For other games with a matching list, the cabinet compiles it on first launch and renames the completed temporary file into place. If saving fails, the compiled programs still work in memory. Keep shader storage enabled. Gameplay never extends a list, so new effects can still compile on first use. Never package desktop GL binaries, games, saves, BIOS files or cartridge caches. Update `runtime.sha256` after changing the runtime.

### Optional CHD conversion

Install [MAME chdman](https://docs.mamedev.org/tools/chdman.html) and use Python 3 on a computer. The first command previews the CHDs directly inside the chosen folder. The second **replaces each verified disc in place**. Original filenames stay the same. Allow space for one temporary disc.

```sh
python3 tools/recompress-chds.py "/path/to/discs"
python3 tools/recompress-chds.py "/path/to/discs" --replace
```

The script uses ordinary zlib for data and allows CD FLAC for audio. It checks each new file with `chdman verify` and compares the disc checksums and geometry before replacing the original. It skips existing zlib files, links and subfolders. Run the same command again to resume. Files can grow. The tradeoff is lower decoding work on some Dreamcast games.

### Arcade ROM compatibility

#### Check an arcade ZIP

Download [check-arcade.py](tools/check-arcade.py) and run it on your computer with Python 3.8 or later. Give it one ZIP, a folder of ZIPs or the root of the GAMES drive.

```sh
python3 check-arcade.py "/path/to/polepos.zip"
```

It checks the required contents of the 25 standalone FBNeo and MAME 2003 sets in the copier. It ignores optional chips, extra files and unrelated games. A match confirms the expected data inside the ZIP. Older split sets and alternate Double Axle revisions can play even if they differ from these references.

#### Reference data

Use one Full Non-Merged ZIP per game when testing the `fbneo` and `mame2003` folders. Match the contents to the pinned core’s ROM definitions. For MAME 2003 use [the 0.78 reference XML](https://github.com/libretro/mame2003-libretro/blob/6db8b53904ec210b09f998b9e2299d650c6d7614/metadata/mame2003.xml). For FBNeo use the arcade DAT generated from [1.0.0.03 build e1be567](https://github.com/libretro/FBNeo/tree/e1be567154d9257682073ab3c83c8869659a6736). Check the size and CRC32 of each ROM inside the ZIP, plus SHA-1 where supplied. ZIP compression and timestamps can change the archive hash.

Test each ZIP in its own game folder without parent or sibling ZIPs. The MAME core still supports older split Pole Position sets through `polepos1.zip`, but the copier only installs `polepos.zip` and `polepos2.zip` in their respective folders.

## Build the SD image

On Linux, install Git, GNU Make, Python 3.11+, util-linux (`sfdisk`, packaged as `fdisk` on Debian), mtools, dosfstools, fakeroot and e2fsprogs 1.47+. Use a filesystem that supports sparse files and hard links, such as ext4. No SD card, mounts or root access needed.

```sh
git clone git@github.com:blyndcide/supreme-runout.git
cd supreme-runout
make image
```

`make image` builds the compact release image at `build/supreme-runout.img`. Move it aside before rebuilding. Never run the cabinet boot script on a desktop.

The builder uses the Git index for SYSTEM settings, scripts, `GAMES/games.json`, `GAMES/ControlRemaps/<core>/*.rmp`, `GAMES/GameOverrides/<core>/*.cfg` and optional `GAMES/<system>/<game>/cover.jpg` files. Stage intentional edits first. It checks the staged files in `runtime/` against `runtime.sha256`, creates both filesystems from scratch, checks them, then reads back the partition table, catalog and every SYSTEM file. Untracked games, BIOS files, art and saves are not inputs. Filesystem IDs and timestamps can differ between builds.

The image builder assembles prebuilt ARM binaries. To update the runtime, stage the reviewed binaries and licenses under `runtime/` (use `git add -f` for new files only), then update and stage `runtime.sha256`. Paths in the manifest are relative to `runtime/`. Check them with `(cd runtime && sha256sum -c ../runtime.sha256)`.

## First boot and storage

For a separate test output, `make compact` uses the same layout and writes `build/supreme-runout-compact.img`. For the older 28,000 MiB layout on cards of at least 32 GB, `make fixed` writes `build/supreme-runout-fixed.img` without automatic expansion.

The 1,540 MiB image targets 2 GB through 512 GB cards. Flashing erases the card. Verify the flash and optionally add up to about 488 MiB of games before the first boot. Safely eject the card and insert it with the cabinet off. Keep power on during setup. Wait for the selector or follow the restart message. Power off before moving the card back to the PC to add more games. If setup pauses, check the card and back up any files before attempting repairs.

Only the compact build includes `GAMES/INSERT IN CABINET TO EXPAND STORAGE.txt`. Deleting it has no effect on expansion. After setup, the first writable mount removes the notice if it still matches the copy on SYSTEM. User edits are preserved.

The compact layout places the 512 MiB journaled SYSTEM partition (p5 inside p2) first on disk. GAMES remains p1 and starts at 514 MiB. Both FAT32 tables have space for the largest supported card, so cluster addresses stay fixed. Some versions of `sfdisk --verify` count the space before p1 and then count p5 again. Check the exact sector boundaries with `tests/image.py`. Do not reorder partition entries.

Before mounting GAMES, the helper checks the device, original partition records, FAT32 headers and both allocation tables. It extends p1 to the end of the card, updates the backup boot record and free-space information, then updates the primary boot sector. Each sector is flushed and read back. A retry recognizes completed writes. Power loss during a sector write can still damage the card. The helper removes `/mnt/expand.pending` after success. If Linux cannot refresh p1 live, the cabinet asks for a power cycle before using GAMES.

For off-cabinet tests, set `QEMU_ARM` to the ARM user emulator and `LIBROOT` to the cabinet runtime root before running both checks.

```sh
python3 tests/image.py build/supreme-runout.img
python3 tests/expand.py build/supreme-runout.img
```

The expansion tests run the packaged ARM helper on sparse regular files. They check content preservation, interrupted updates, invalid layouts and allocation beyond the initial boundary. Only a cabinet test can verify the display, device checks, live partition refresh and return to the selector.

## Developer tests

Run `make test` on Linux with GNU Make, a C++17 compiler, Python 3, curl and sha256sum. It downloads the pinned [nlohmann/json](https://github.com/nlohmann/json/tree/v3.11.3) header (MIT), checks its hash and tests game discovery and launch arguments without ROMs.

## Cabinet binaries

Use an ARM hard-float toolchain (tested with GCC 8.3), SDL2, SDL2_image, SDL2_ttf and ALSA. Set `BOARD_SYSROOT` to the target development tree and `LIBROOT` to the matching runtime root if separate. Both use `usr/` beneath the root. Set `CROSS_COMPILE` to the compiler prefix including the trailing hyphen.

`make cabinet` builds `build/menu`, `build/demo`, `build/volkeys` and `build/first-boot`. Review and copy them to `runtime/sdl/menu`, `runtime/sdl/demo`, `runtime/volkeys` and `runtime/first-boot` before updating the manifest. Supply a licensed TrueType font as `runtime/sdl/menu.ttf` (tested with DejaVu Sans Condensed).

### Steering

The RetroArch udev patch shapes only the cabinet's `bte_controller` wheel (`ABS_X`) at device open and on each report. The selector and attract watcher still read raw input.

`SYSTEM/retroarch.cfg` sets `input_steering_deadzone = "0.020000"` and `input_steering_center_gain = "0.600000"`. After removing the deadzone and rescaling the remaining travel to 0–1, the output magnitude is `x * (1 - (1 - gain) * (1 - x)^2)`. Both directions reach full lock. Keep the frontend stick response linear and additional core deadzones at zero to avoid stacking adjustments.

For linear steering in one game, add `input_steering_center_gain = "1.000000"` to its existing `GAMES/GameOverrides/<core>/<ROM stem>.cfg`. Set `input_steering_deadzone = "0.000000"` there to remove the wheel deadzone too.

The [Dreamcast port of Sonic R](https://github.com/jnmartin84/sonic-r/blob/main/source/dc/src/platform_dc.c#L717-L741) converts the stick to left and right button presses. The `sonicr.opt` preset alone enables Flycast Lite's **Wheel for Digital Steering** option. It applies the existing cabinet curve to steering through RetroArch, then Flycast uses the resulting stick magnitude to decide how often to turn. Each decision lasts two emulated video refreshes. Centering the wheel stops the turn immediately. Disable this option to restore the port's original threshold.

### FinalBurn Neo

The 14 driving presets pass the wheel through without the core's thumbstick deadzone. The pedal filters are unchanged. The System 32 presets select linear steering so RetroArch controls the response curve.

Hot Chase ignores steering offsets of 1–4 counts from center (128). In a straightaway replay, offsets of 16 and above produced the same turn. Its FBNeo driver maps the wheel's nonzero range to offsets 5–16 in each direction. The shared WEC Le Mans driver keeps its original behavior.

The default preset uses RGB565 and requests 96 ms of audio buffering. FBNeo's Manual mode uses frontend buffer feedback. Below 33% it may skip one draw, then must draw the next frame. Audio, inputs and the emulated CPUs continue on every frame. OutRunners and Rad Rally keep their separate pacing settings.

Power Drift and Slip Stream request 128 ms throughout the game to cover short stalls. The extra 32 ms can increase sound delay. Power Drift uses FBNeo's existing Y-board worker at 320 × 224 for sprites and rotation. If the worker is unavailable, the main thread draws the entire frame.

F1 Exhaust Note and Slip Stream use the existing System 32 sprite and mixer workers. The F1 Exhaust Note V60 shortcut checks the running instructions, RAM base, branch condition and interrupt state. It advances the wait counter for complete loop iterations in the current slice, leaving the interpreter to execute the final iteration. When testing, compare audio and video at identical draw rates with the same DIP settings.

Slip Stream's V60 shortcut batches the menu loop over inactive entries only. It verifies the instructions, registers, interrupt state and remaining cycles, then stops before an active entry and leaves the final iteration to the interpreter.

### MAME 2003

Pole Position and Pole Position II use a relative dial. MAME converts wheel deflection to a dial speed of up to 3 steps per frame before the game's sensitivity setting. Other dial games keep 7. The conversion carries fractional steps across frames and clears them when the wheel returns to center.

Double Axle and Super Chase share the TC0480SCP tile chip. For unrotated 320-pixel rows, MAME draws the visible background directly. Both presets use 30 kHz audio and request 96 ms of buffering. With automatic frameskip they normally draw 40 frames per second, dropping to 30 under sustained load. The games still process 60 frames of input and audio per emulated second.

### Attract mode

The boot script sources `sdl/frontend.sh` in its own shell so it can restore the stock system after the selector returns. The selector writes a launch request to `/run/openroad-launch` and exits with code 11. The shell reads the four pipe-separated fields as data. The catalog excludes pipes and newlines from filenames. The launcher uses `exec` to replace itself with RetroArch. Manual launches run without the attract mode helper.

The presence of `/mnt/demo-enabled` on SYSTEM enables automatic launches. Only the selector toggle writes this setting. After 60 idle seconds the selector chooses a game with a ROM, avoiding the last game when possible. For an automatic launch the boot shell starts the game and a separate `sdl/demo` input watcher. The watcher exits on input or controller loss, leaving the shell waiting only for the game. Returning to the menu starts a fresh idle minute.

For the first two seconds after an automatic launch, the watcher learns the shifter's resting position. This allows for delayed position reports during loading. Steering, pedals and buttons can take over immediately.

If the watcher times out after 600 seconds it returns 11. The shell sends one SIGTERM to the game and waits for normal shutdown. Only a clean timed exit starts the next selection immediately. Install `sdcard_update.sh`, `menu`, `demo`, `frontend.sh` and `run.sh` together.

## Emulator sources and patches

The release builds of FBNeo, Supreme Runout Arcade 0.78 (based on MAME 2003), Mupen64Plus-Next and Flycast Lite come from the [modified source archives](sources/README.md). Those archives already include the patches. To start from upstream instead:

Apply each patch with `git apply` in a clean checkout of the linked revision. Retain upstream notices and license terms.

- [FBNeo](https://github.com/libretro/FBNeo/tree/e1be567154d9257682073ab3c83c8869659a6736): `patches/fbneo.patch` adds separate low and high inputs, faster System 32 rendering and CPU paths, and adaptive drawing for Rad Rally. Build the libretro target in `src/burner/libretro` with `platform=rpi3 USE_CYCLONE=0`.
- [MAME 2003](https://github.com/libretro/mame2003-libretro/tree/6db8b53904ec210b09f998b9e2299d650c6d7614): `patches/mame2003.patch` adds cabinet controls, Double Axle rendering and sound improvements, and checks `polepos1.zip` for missing Pole Position files without rewriting archives. Build with `platform=rpi3`.

Keep the matching game remaps with both cores. Lever up selects low and down selects high. OutRunners uses its own shift buttons.

- [RetroArch](https://github.com/libretro/RetroArch/tree/d9b9d6edd114627615f8de2844e45d76a63d41f7): `patches/retroarch.patch` adds Mali framebuffer overrides and game-only control saves and portable per-game overrides. Core `.cfg` and `.opt` files stay on SYSTEM. Core remaps provide initial values, never the save destination.
- [Flycast](https://github.com/libretro/flycast/tree/8e4fa54e26232d6d54d3b0adca163ae7e617b9bd): `patches/flycast.patch` adds two-session MIL-CD support, a separate core name, cabinet inputs, sparse NAOMI loading and shared shader warmup. Set `FLYCAST_SRC` to the patched checkout and run `./build-flycast.sh` with the above toolchain and target libmali. Install the resulting `flycast_libretro.so` from the parent of the checkout in `runtime/flycast-lite/`.
- [PPSSPP v1.17.1](https://github.com/hrydgard/ppsspp/tree/d479b74ed9c3e321bc3735da29bc125a2ac3b9b2) uses `patches/ppsspp-1.17.1.patch`. The older experiment in `patches/ppsspp.patch` targets [a different revision](https://github.com/hrydgard/ppsspp/tree/f693ca18084e0860948d8d0312bce69a0c85d01f). Apply only the versioned patch for this build.

### Burnout Legends on PPSSPP

From the repository root, with the ARM hard-float toolchain on PATH, `BOARD_SYSROOT` set and CMake and Ninja installed, build in a scratch directory.

```sh
repo=$PWD
work=$(mktemp -d)
(
    set -e
    cd "$work"
    git clone --branch v1.17.1 --depth 1 --recurse-submodules --shallow-submodules https://github.com/hrydgard/ppsspp.git
    git -C ppsspp apply "$repo/patches/ppsspp-1.17.1.patch"
    bash "$repo/sources/build-ppsspp.sh"
)
```

Install `$work/ppsspp_libretro.so` in `runtime/cores/` and update `runtime.sha256`. Keep the matching [VFPU math tables](https://github.com/hrydgard/ppsspp/tree/v1.17.1/assets/vfpu) in `runtime/system/PPSSPP/vfpu/`. PSP flash fonts are omitted.

The US disc (`ULUS10025`) uses specialized lighting and texture shaders on GLES. Its bundled `system/PPSSPP/ULUS10025.glshadercache` contains only shader identifiers and program pairs recorded during test runs using the cabinet's graphics feature flags. PPSSPP checks the version and graphics flags before compiling these programs on the device. A compatible player cache takes priority. PPSSPP can still compile additional effects during play and save its own cache. Leave the bundled list separate from player saves.

Check the race start, traffic collisions, Impact Time and recovery on Interstate Loop. Repeat after exiting normally to exercise the player cache. Compare the same car and track. Desktop rendering timings cannot establish Mali frame rates.

## Layout

`GAMES` maps to FAT32 partition 1. `SYSTEM` maps to ext4 logical partition 5, mounted at `/mnt`. Preserve the empty `sdcard_update` marker and executable script. Create the `roms` mount point and writable save and state directories, including the separate Flycast Lite directories. The builder supplies the runtime. Users add their own firmware under `GAMES/bios/` (see README). Flycast Lite uses `SYSTEM/flycast-lite/system/dc/dc_boot.bin` if present and ReIOS otherwise.

Review noncommercial restrictions (including FBNeo and MAME 2003) before publishing the repository.

The SD image belongs in GitHub Releases, not in this repository. Build it from a clean filesystem, not a used card. Confirm redistribution rights for cover art before publishing. Review component licenses and package required notices and corresponding source before distribution.

## Private ARM replay tests

The optional replay tool runs the packaged ARM cores under QEMU. Use a private, disposable **copy** of a populated GAMES directory. Each game gets a separate working directory for saves and firmware. Keep the results private because they can include game screenshots, filenames and local test data. The runtime image builder reads none of these files.

With the ARM toolchain on PATH and `QEMU_ARM` and `LIBROOT` set, choose a new output directory for each run.

```sh
python3 tests/replay.py "$PRIVATE_GAMES_COPY" build/replay-baseline --frames 900
python3 tests/replay.py "$PRIVATE_GAMES_COPY" build/replay-pressure --frames 900 --budget --stall-ms 90
```

- The baseline calls each core directly. The software renderers receive a fixed sequence of controller inputs, including coin, Start, analog steering and pedals. This checks the core interface. It cannot prove that the player reached a race or drove successfully.
- For hardware renderers the probe stops after the core accepts the game. It never tells a renderer that a GPU context exists. A successful load does not establish graphics, sound or exit behavior.
- On Linux with a systemd user session, `--budget` creates a temporary scope per core with a 192 MiB pressure threshold, 256 MiB limit and no swap. The limit includes QEMU and charged file cache. The actual cabinet shares its RAM with the kernel and uses zRAM.
- `--stall-ms` pauses the frontend every 360 steps starting at step 180 and lowers the simulated audio fill level. Each subsequent step pays off 3 ms of the simulated delay. This tests recovery after a stall. It does not benchmark an SD card.
- Compare `results.csv` between runs with identical settings. Audio and video fingerprints sample the streams and may change in nondeterministic games. Timing columns measure the host under emulation. Never report them as cabinet FPS or actual audio underruns.

## Selector and controls

RetroArch looks for a game remap first. If it finds none, it loads `GAMES/ControlRemaps/<core>/<core>.rmp` and saves changes under the game's name. Flycast Lite uses `FlycastArcade/FlycastArcade.rmp` for ZIPs and `FlycastLite/FlycastLite.rmp` for discs. Both save in `FlycastLite`. Keep this selection in sync in `patches/retroarch.patch` and `src/controls.hpp`.

In `controls.json`, each `defaults` entry describes the matching template. Its map includes the device, the eight inputs below and the destination for Music. Its nine labels name controller inputs. When the mapping differs, the guide falls back to RetroPad labels. Each reviewed title has an independent remap so changes to the defaults only affect games without remaps.

`SYSTEM/sdl/controls.json` ships next to the selector. Each game key combines the lowercase system folder and ROM filename. Games with the same layout can share a profile. For each profile, `map` holds the controller device ID followed by eight RetroPad destinations. The `actions` array uses those same eight positions.

| Position | Cabinet input | RetroPad source |
|---|---|---|
| 1 | Gas | R2 |
| 2 | Brake | L2 |
| 3 | Shifter up | Up |
| 4 | Shifter down | Down |
| 5 | Red | X |
| 6 | Left orange | B |
| 7 | Right orange | A |
| 8 | Start | Start |

If yellow Music has an action when pressed alone, add a separate `music` field to the profile. For example, Gran Turismo 2 Arcade uses `"music": {"id": 9, "action": "Hold to reverse"}`. The source is RetroPad Y. The ID is its remapped destination. Keep the eight existing entries in `actions`. For profiles with this field, changing the Y destination switches the guide to the player's current button labels.

For `crazytaxi.chd`, the red button maps to RetroPad R3. Flycast Lite sends Start plus B, Y or A to virtual Dreamcast controller C on each press. Keep port 3 set to a standard controller. The shifter and right orange use controller A, so camera changes leave the gear alone. The NAOMI ZIP uses its own arcade inputs.

Keep `input_enable_hotkey_btn = "2"` in both `SYSTEM/retroarch.cfg` and the cabinet controller profile. RetroArch checks the explicit binding when suppressing menu actions during a shortcut. With only the controller profile set, pressing Music can clear the highlighted assignment in Port 1 Controls.

Follow the [cabinet mapping notes](CONTROLS.md). Check the platform, controller mode and default in-game settings before assigning an action. Keep the native button label when uncertain. Leave unused entries empty. The wheel and cabinet shortcuts are drawn separately. A guide describes the game's default settings. An in-game change, such as selecting a different controller type inside a game's options, can still affect accuracy.

Manual launches wait for a fresh Start press and release. Left orange returns to the selected game. Automatic launches show the guide for five seconds, then start with the existing ten-minute watcher. Taking over during the guide starts a manual game. The guide, artwork, font cache and input check all live in the selector process, which exits before gameplay. The extra transition texture is used only with an accelerated SDL renderer.

With the cabinet build environment set, run `make test-panel` to exercise the actual ARM SDL code under QEMU. This test creates placeholder filenames in a temporary directory, renders all guides and checks the launch buttons and timing. For still previews, run the menu from a scratch directory containing `menu.ttf` and `controls.json`. Pass `--preview`, `--guide-preview`, `--attract-preview`, `--boot-preview` or `--inputs-preview`, followed by the GAMES directory and optional zero-based index from `--list`. The input preview uses simulated readings.

## Renderer and memory optimizations

- Flycast Lite recycles the ARM32 compiler's intermediate instructions after emitting each block. Relinking retains the final condition. Debug builds keep the original instruction lists. The 17 MiB SH4 and 1 MiB ARM7 code buffers use a page-aligned, uninitialized section. The linker checks branch reach and initialization flushes the emitted helper instructions. The shader pool remains unchanged.
- FBNeo draws visible road and tile spans in Full Throttle and clips sprite and tile work in Big Run. The 68000 path skips a callback when no driver registered one. The renderer regression test checks synthetic layers, tile maps, priorities and zoomed sprites.
- GLideN64 processes complete linear CI8, RGBA16 and IA8 rows in groups of eight. The latter two use ARM NEON. Short, wrapping or repeated rows retain the scalar path. Run `python3 tests/texture_rows.py --arm` to check both parity cases and TMEM boundaries on ARM.

## Rebuild RetroArch

The default image keeps the full cabinet frontend. The optional English-only build removes network features, achievements, online updates, microphone, run-ahead, rewind and several unused desktop integrations. It keeps RGUI, udev, ALSA, Mali GLES, remapping and the cabinet steering curve. Compare with the full build on the same cabinet before deciding whether the memory savings are useful.

Use the patched RetroArch revision linked above, a clean scratch directory, the ARM toolchain on PATH and the same `BOARD_SYSROOT`, `LIBROOT` and `QEMU_ARM` as the menu tests. The sysroot must have the board's pkg-config files under `usr/lib/pkgconfig`. With `RETROARCH_SRC` pointing to a local Git checkout that includes the specified revision, run from the project root.

```sh
project=$PWD
work=$(mktemp -d)
git -C "$RETROARCH_SRC" archive d9b9d6edd114627615f8de2844e45d76a63d41f7 | tar -x -C "$work"
cd "$work"
patch -p1 < "$project/patches/retroarch.patch"
bash "$project/sources/build-retroarch.sh"
```

The default output is `retroarch-cabinet`. To try the optional smaller build, start in another clean tree and pass `--lite` to the script. It produces `retroarch-lite`. Both builds check dynamic binding under QEMU.

For the normal image, copy `retroarch-cabinet` to `runtime/retroarch`. Update its entry in `runtime.sha256` and stage both files before building. Run `make test-content` from the project root with the same ARM environment. It tests the packaged full frontend against a synthetic core and cartridge, including custom filenames, explicit retention, rejected loads and unloads.
