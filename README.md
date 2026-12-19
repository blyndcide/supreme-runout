# Supreme Runout

Play arcade and console racing games on the **Arcade1Up OutRun Supreme** with the original wheel, pedals and shifter. No board replacement or firmware flashing is needed. Some custom game control configuration is included. Bring your own ROMs and BIOS files.

## Quick start

1. **[Download the SD card image](https://github.com/blyndcide/supreme-runout/releases/download/v1.05/supreme-runout.img.zip)** or [build it yourself](BUILD.md). Extract the ZIP, then flash `supreme-runout.img` to a 32 GB or larger card with [balenaEtcher](https://etcher.balena.io/) or [Win32 Disk Imager](https://sourceforge.net/projects/win32diskimager/). **Flashing erases the card.** Verify the write before continuing.
2. **Add your games.** Open `GAMES` and put each ROM in its matching folder. The game folders are already there. If Windows asks to format `SYSTEM`, **cancel**.
3. **Play.** Safely eject the card and insert it with the cabinet powered off. Power on, turn the wheel to browse and press **Start** or step on the gas.

```text
GAMES/
├── dreamcast/
│   └── Crazy Taxi/
│       ├── crazytaxi.chd
│       └── cover.jpg
└── n64/
    └── Mario Kart 64/
        └── mk64.z64
```

The menu finds games automatically. The folder name is the display title. Cover art is optional: use `cover.jpg`, `cover.jpeg` or `cover.png`.

## What's new in 1.05

The loading screen now shows how to return to the game selector: hold the yellow button and tap the left orange button twice within three seconds.

**Crazy Taxi** is the only supported NAOMI game. Put the unmodified split-set `crzytaxi.zip` in `GAMES/dreamcast/Crazy Taxi (NAOMI)/` and `naomi.zip` in `GAMES/bios/`. Keep both zipped. The copy script recognizes both names. The Dreamcast version stays in `GAMES/dreamcast/Crazy Taxi/` as `crazytaxi.chd`. Use the exact folder and file names for the arcade memory settings and controls.

- In Dreamcast Crazy Taxi, push the shifter up for Drive and down for Reverse. On NAOMI, hold both orange buttons and Start for two seconds for Test, or both orange buttons and the brake for Service.
- Flycast Lite preloads 40 shared shader programs compiled on the Supreme cabinet. New effects can still cause a first-use hitch. Quitting normally saves up to eight additional shader IDs for future launches. Incompatible binaries fall back to compilation.
- The arcade version creates its own local cache from your ROM on first launch. Neither this cache nor the game and BIOS files are distributed.

## Arcade changes in 1.04

OutRunners and Rad Rally use a faster System 32 renderer. Double Axle has smoother audio and supports two ROM revisions. The performance logger has been removed.

- **Double Axle:** Put one unmodified `dblaxle.zip` in `GAMES/mame2003/Double Axle/`. The newer parent set includes the complete sound data and plays a little differently. The older 0.78 set still works but can have missing sounds. No separate sound file is needed.
- **Pole Position I and II:** For split sets, keep the companion `polepos1.zip` beside the selected game ZIP. Don't merge or rename the archives.
- **Two-speed shifter:** On supported arcade games, push up for low and pull down for high. Returning to center keeps the selected gear. OutRunners uses separate shift inputs.

## BIOS files

You can add these files at any time. On every startup, the cabinet copies missing files from `GAMES` without overwriting existing settings.

| File | What it does |
| --- | --- |
| `GAMES/bios/scph5501.bin` | US PlayStation BIOS (NTSC-U). |
| `GAMES/bios/scph5502.bin` | European PlayStation BIOS (PAL). |
| `GAMES/bios/naomi.zip` | Required for Crazy Taxi (NAOMI). |
| `GAMES/bios/dc_boot.bin` | Optional Dreamcast BIOS. Flycast Lite uses its built-in ReIOS replacement if this file is missing. |

## Controls

| Action | Control |
| --- | --- |
| Quit to game selector | Hold yellow and tap left orange twice within 3 seconds |
| Open RetroArch Quick Menu | During a game, hold yellow and press Start |
| Play factory games | Select **Return to OutRun Supreme** or power off and remove the card |

To remap a game, open **Quick Menu → Controls → Port 1 Controls**. Then choose **Controls → Manage Remap Files → Save Game Remap File**.

## Game folders

| Folder | System | Emulator |
| --- | --- | --- |
| `dreamcast` | Dreamcast and Crazy Taxi (NAOMI) | Flycast Lite |
| `n64` | Nintendo 64 | Mupen64Plus-Next |
| `ps1` | PlayStation | PCSX-ReARMed |
| `psp` | PSP | PPSSPP |
| `mame2003` | Arcade | MAME 2003 |
| `fbneo` | Arcade | FinalBurn Neo |

### Menu order and ROM selection

The menu lists folders in the order written in `GAMES/games.json`, followed by unlisted games alphabetically. Without the file, everything sorts alphabetically.

```json
{
  "Mario Kart 64": {},
  "Crazy Taxi": {},
  "Pole Position": {"rom": "polepos.zip"},
  "Pole Position II": {"rom": "polepos2.zip"}
}
```

Use `{}` for automatic detection. If a folder contains multiple ZIPs, `rom` selects which one to launch. Keep arcade ZIP filenames intact. Folders with only cover art stay hidden until you add a game.

See [games.json](GAMES/games.json) for the full list of preconfigured games and their folder names.

## Custom work

A dump of the cabinet's NAND revealed an update hook in `/etc/init.d/rcS`. When the `sdcard_update` marker is present, the hook runs `sdcard_update.sh` from the SD card's fifth partition. This starts the menu without modifying the cabinet.

The cab's H616 board only has **256 MB of RAM**. The wheel menu exits before each game to free memory. RetroArch and selected cores are cross-compiled for the board's 32-bit ARM libraries. PPSSPP is tuned for the board.

A patch to RetroArch's Mali video driver lets you set the framebuffer resolution per game using RetroArch overrides. The menu returns to 1280×1024 when you exit a game.

**Flycast Lite** is a custom [Flycast](https://github.com/libretro/flycast/tree/8e4fa54) build compiled to use less memory than current releases. It adds support for MIL-CD images converted from CDI to CHD.

[Modified core sources and build instructions](sources/README.md) are included for FinalBurn Neo, the MAME 2003 derivative and Flycast Lite.

## Credits

Thanks to Mystery Encoder and Team Encoder for [Rad Mystery](https://team-encoder.com/RadMystery). Early builds used their S.A.M. menu and drew on their approach to per-game resolutions.

This independent project uses [RetroArch](https://www.retroarch.com/) and the emulator cores listed above, each under its own license. It isn't affiliated with Arcade1Up.
