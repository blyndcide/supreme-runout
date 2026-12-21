# Supreme Runout

Play arcade and console racing games on the **Arcade1Up OutRun Supreme** with the original wheel, pedals and shifter. No board replacement or firmware flashing is needed. Some custom game control configuration is included. Bring your own ROMs and BIOS files.

## Quick start

1. **[Download the SD card image](https://github.com/blyndcide/supreme-runout/releases/download/v1.07/supreme-runout.img.zip)** or [build it yourself](BUILD.md). **Flashing erases the card.** Back up anything you want to keep. Extract the ZIP, then flash `supreme-runout.img` to a 2 GB to 512 GB card with [balenaEtcher](https://etcher.balena.io/). Verify the write. If Windows asks to format `SYSTEM`, **cancel**.
2. **Let the cabinet expand the card.** `GAMES` starts with about 510 MiB free. You can add games that fit now. Safely eject the card, insert it with the cabinet off and power on. The cabinet expands `GAMES` to use the remaining space and keeps any games you added. Leave it on until setup finishes. Restart only if prompted.
3. **Add your games.** Once the selector appears, power off before moving the card back to your computer. Open `GAMES` and put each ROM in its matching folder. The game folders are already there.
4. **Play.** Safely eject the card and insert it with the cabinet powered off. Power on, turn the wheel to browse and press **Start** or step on the gas.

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

[Changelog](CHANGELOG.md)

## BIOS files

You can add these files at any time. On every startup, the cabinet copies missing files from `GAMES` without overwriting existing settings.

| File | What it does |
| --- | --- |
| `GAMES/bios/scph5501.bin` | US PlayStation BIOS (NTSC-U). |
| `GAMES/bios/scph5502.bin` | European PlayStation BIOS (PAL). |
| `GAMES/bios/naomi.zip` | Required for Crazy Taxi (NAOMI). |
| `GAMES/bios/dc_boot.bin` | **Required for Sonic R.** Optional for most other Dreamcast games, but recommended for best compatibility. Without this file, Flycast Lite uses its built-in ReIOS replacement. |

## Controls

| Action | Control |
| --- | --- |
| Quit to game selector | Hold yellow and tap left orange twice within 3 seconds |
| Open RetroArch Quick Menu | During a game, hold yellow and press Start |
| Play factory games | Select **Return to OutRun Supreme** or power off and remove the card |

On supported two-speed arcade games, push up for low and pull down for high. In Crazy Taxi, push up for Drive and down for Reverse. For NAOMI Test, hold both orange buttons and Start for two seconds. For Service, hold both orange buttons and the brake.

To remap a game, open **Quick Menu → Controls → Port 1 Controls**. Exiting normally saves your changes for that game automatically, even for games you add yourself. To save immediately, choose **Controls → Manage Remap Files → Save Game Remap File**.

New games start with the emulator's preset if available. Games with the same filename stem and emulator share a remap, even in different folders. Names matching the emulator or containing `~` use a `games` subfolder to protect the preset.

### Back up or share controls

Exit the game normally and wait for the selector before switching off. In Windows, open `ControlRemaps` on **GAMES**. Copy the `.rmp` file from the emulator's folder to share it. The recipient should back up any existing file and put the new one in the same folder. The filename before `.rmp` must match the game's filename without its extension. Files named after an emulator change its defaults, not just one game.

For example, `dreamcast/Sonic R/sonicr.cdi` uses `ControlRemaps/FlycastLite/sonicr.rmp`. The preset maps gas to accelerate, the red shifter button to jump, and brake to both Dreamcast triggers. The normal Brake Pedal entry is unassigned by design: `GameOverrides/FlycastLite/sonicr.cfg` sends the pedal to both shoulder inputs. Share both files together. The game is not included.

For settings such as steering response, use **Quick Menu → Overrides → Save Game Overrides** after adjusting the setting. Unlike remaps, overrides require a manual save. The `.cfg` goes in `GameOverrides/<emulator>/` on GAMES. Removing it also removes any custom settings shipped for that title. Only use settings files you trust.

Back up `ControlRemaps` and `GameOverrides` before reflashing. On 1.05 and earlier, copy the contents of `SYSTEM/remaps` using Linux first. Restore just the mappings you want to keep so you don't replace newer defaults. Safely eject the card when finished.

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

### Arcade games

- **Crazy Taxi (NAOMI):** Put the unmodified split set `crzytaxi.zip` in `dreamcast/Crazy Taxi (NAOMI)/` and `naomi.zip` in `bios/` on GAMES. Keep both zipped. This is the only supported NAOMI game. For Dreamcast, use `dreamcast/Crazy Taxi/crazytaxi.chd` instead.
- **Double Axle:** Use one unmodified `dblaxle.zip` in `mame2003/Double Axle/`. The older 0.78 set can lack some sounds.
- **Pole Position I and II:** For split sets, keep `polepos1.zip` beside the selected game ZIP.

## Custom work

A dump of the cabinet's NAND revealed an update hook in `/etc/init.d/rcS`. When the `sdcard_update` marker is present, the hook runs `sdcard_update.sh` from the SD card's fifth partition. This starts the menu without modifying the cabinet.

The cab's H616 board only has **256 MB of RAM**. The wheel menu exits before each game to free memory. RetroArch and selected cores are cross-compiled for the board's 32-bit ARM libraries. PPSSPP is tuned for the board.

A patch to RetroArch's Mali video driver lets you set the framebuffer resolution per game using RetroArch overrides. The menu returns to 1280×1024 when you exit a game.

**Flycast Lite** is a custom [Flycast](https://github.com/libretro/flycast/tree/8e4fa54) build compiled to use less memory than current releases. It adds support for MIL-CD images converted from CDI to CHD.

[Modified core sources and build instructions](sources/README.md) are included for FinalBurn Neo, the MAME 2003 derivative and Flycast Lite.

## Credits

Thanks to Mystery Encoder and Team Encoder for [Rad Mystery](https://team-encoder.com/RadMystery). Early builds used their S.A.M. menu and drew on their approach to per-game resolutions.

This independent project uses [RetroArch](https://www.retroarch.com/) and the emulator cores listed above, each under its own license. It isn't affiliated with Arcade1Up.
