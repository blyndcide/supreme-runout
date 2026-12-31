# Supreme Runout

Play arcade and console racing games on the **Arcade1Up OutRun Supreme** with the original hardware. No board replacement or firmware flashing is needed. Some games include control presets. Bring your own ROMs and BIOS files.

**No permanent cabinet changes.** Supreme Runout keeps your saves and settings on the SD card. It temporarily unmounts the stock settings volume to free RAM on supported cabinets and restores it before returning to the stock menu. To boot the original software, power off, remove the card and power back on.

[Quick start](#quick-start) · [Arcade ROM sets](#arcade-games) · [RetroArch controls](#remap-controls) · [Changelog](CHANGELOG.md)

> The experimental branch includes a new selector and game guides. The linked v1.12 download uses the earlier selector. Build this branch to try the changes below.

## Quick start

1. **[Download the SD card image](https://github.com/blyndcide/supreme-runout/releases/download/v1.12/supreme-runout.img.zip)** or [build it yourself](BUILD.md). **Flashing erases the card.** Back up anything you want to keep. Extract the ZIP, then flash `supreme-runout.img` to a 2 GB to 512 GB card with [balenaEtcher](https://etcher.balena.io/). Verify the write. If Windows asks to format `SYSTEM`, **cancel**.
2. **Let the cabinet expand the card.** `GAMES` starts with about 488 MiB free. You can add games that fit now. Safely eject the card, insert it with the cabinet off and power on. The cabinet expands `GAMES` to use the remaining space and keeps any games you added. Leave it on until setup finishes. Restart only if prompted.
3. **Add your games.** Once the selector appears, power off before moving the card back to your computer. Open `GAMES` and put each ROM in its matching folder. The game folders are already there.
4. **Play.** Safely eject the card and insert it with the cabinet powered off. Move the **shifter** up or down to choose a core. Turn the **wheel** to choose a game, then press **Start** or step on the gas to see the controls. Press **Start** again to play or **left orange** to go back.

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

The menu finds games automatically. The folder name is the display title. For optional cover art, use `cover.jpg`, `cover.jpeg` or `cover.png`. A 1,000-pixel-wide image works well. Oversized or missing covers get a built-in illustration.

## How to play

The controls screen waits for you. Games with a preset show their actions. Games you add start with [default controls for their system](CONTROLS.md#games-you-add). Try **left orange** for a coin in arcade games. If you change a layout, the guide shows RetroArch’s button names when it can read the mapping. To check or change them, hold **Music** and press **Start** in the game.

To check your wheel, pedals, shifter and buttons, select **System** and press the **red shifter button**. Hold **left orange** to return. This screen reads the controls without changing calibration.

## Attract mode

Press the **yellow Music button** on the selector to switch between **ATTRACT ON** and **ATTRACT OFF**. The setting appears next to a yellow circle. New cards start with it off and remember your choice.

When enabled, attract mode starts a random game after **one idle minute** on the selector and switches games every **ten minutes**. The controls screen advances automatically after five seconds. Use a control to take over and play for as long as you like. Volume and mute leave the running demo alone.

Returning to the selector or using a control there restarts the one-minute countdown.

## BIOS files

Use `GAMES/bios/` for PlayStation, Dreamcast, NAOMI and Atomiswave firmware. You can add these files at any time. The cabinet copies missing files on startup without overwriting existing settings.

| File | What it does |
| --- | --- |
| `GAMES/bios/scph5501.bin` | US PlayStation BIOS (NTSC-U). |
| `GAMES/bios/scph5502.bin` | European PlayStation BIOS (PAL). |
| `GAMES/bios/naomi.zip` | Required for Crazy Taxi and Jambo! Safari on NAOMI. |
| `GAMES/bios/awbios.zip` | Atomiswave BIOS for Faster Than Speed and Maximum Speed. |
| `GAMES/bios/dc_boot.bin` | **Required for Sonic R.** Optional for most other Dreamcast games, but recommended for best compatibility. Without this file, Flycast Lite uses its built-in ReIOS replacement. |

## Remap controls

1. During a game, hold **Yellow Music** and press **Start** to open the **Quick Menu**.
2. Choose **Controls → Port 1 Controls** and change the assignments.
3. Press **left orange** to go back to the **Quick Menu**, then choose **Resume**.
4. To exit the game and save your controls automatically, hold **Yellow Music** and tap **left orange** twice within 3 seconds.

| Files to share | Folder on the SD card | Example inside that folder |
| --- | --- | --- |
| Controls | `GAMES/ControlRemaps/` | `FlycastLite/sonicr.rmp` |
| Overrides, if present | `GAMES/GameOverrides/` | `FlycastLite/sonicr.cfg` |

## Cabinet controls

Check the guide before each game. The **shifter** can change gears, use items or attack. In many games the **orange buttons** move up and down in menus. When the guide lists **Music**, press the yellow button by itself for that action. The [in-game shortcuts](#remap-controls) still work. See [examples by game](CONTROLS.md).

If a Dreamcast menu asks you to press **A**, use the control marked **(A)** on the guide. For newly added Dreamcast discs, use the **shifter** to move up and down, **red** to select and **left orange** to go back.

To play the factory games, select **Return to OutRun Supreme** or power off and remove the card.

### PlayStation

Use the wheel to steer. Most games use **gas** to confirm. In Chocobo Racing, press **brake** to confirm. In R4, press **red** to confirm and **gas** to cancel.

In **Toy Story Racer**, press **red (Triangle)** for New Game, then tap **gas (X)** for 1 Player. Gas on the first screen chooses Load Game.

**Reverse depends on the game.** In Gran Turismo and Gran Turismo 2 Simulation, stop and hold **left orange**. In Gran Turismo 2 Arcade, hold **Music** instead. Left orange is the emergency brake in Arcade. In Driver, keep the **brake pedal** down after stopping.

### Games for cabinet testing

**South Park Rally (Dreamcast)** — Push the **shifter up** to cycle pickups and pull **down** to use one. Press **red** to throw a race item. In menus, use the orange buttons to move, gas to confirm and brake to go back.

**Road Rash 64** — Push the **shifter up** to kick. Tap **down** to punch or hold **down** to swing your weapon. Press **red** for a wheelie or to confirm. Use the orange buttons to move through menus.

**Crazy Taxi** — On both Dreamcast and NAOMI, press **red** to change views. Shift **up for Drive** and **down for Reverse**. In Dreamcast menus, tap **left orange** to move down, **Music** to move up and **right orange** to select or confirm a save. Shift up to go back. Right orange also engages Reverse while driving.

**Extreme-G and XG2** — **Red** fires your primary weapon and confirms menus. **Left orange** fires your secondary weapon. **Right orange** uses nitro.

**South Park Rally (N64)** — **Red** uses a pickup, **right orange** cycles pickups and **left orange** reverses.

**Atomiswave** — Faster Than Speed and Maximum Speed use Flycast Lite and include wheel and pedal calibration. Keep their ZIPs intact in the matching `dreamcast` folders. Press left orange for a coin and Start to play. Push up for low and pull down for high. Press **right orange** to boost in Faster Than Speed.

Expand the card before copying the full set. To hide a game, remove its ROM from the card. You can leave its cover in place.

**MAME 2003 test games** — Use left orange for a coin. In Super Off Road and Championship Sprint, turning the wheel farther turns the vehicle faster. Center the wheel to stop turning. Use **red** for nitro in Super Off Road. In Spy Hunter II, press **red** for machine guns. Use brake for missiles and right orange for oil or bombs once collected. Pull down to shift up one gear and push up to shift down. World Grand Prix uses analog steering and digital gas and brake.

### NAOMI

- **Jambo! Safari** — Press **red** or push the **shifter up** to throw the rope. Pull the **shifter down** to reel it in.
- **Crazy Taxi NAOMI Service** — To enter service menu, Press Start at the startup white NAOMI logo.
  - **Move down** — Hold both orange buttons and tap the brake once per item.
  - **Select** — Release the controls and press Start in the System Menu. Inside **Game Test Mode**, hold both orange buttons and Start for two seconds (Test).
  - **Exit** — Select Exit to leave each menu.

## Game folders

| ROM folder | System | Emulator folder in `ControlRemaps` and `GameOverrides` |
| --- | --- | --- |
| `dreamcast` | Dreamcast, NAOMI and Atomiswave | `FlycastLite` |
| `n64` | Nintendo 64 | `Mupen64Plus-Next` |
| `ps1` | PlayStation | `PCSX-ReARMed` |
| `psp` | PSP | `PPSSPP` |
| `mame2003` | Arcade | `MAME 2003 (0.78)` |
| `fbneo` | Arcade | `FinalBurn Neo` |

### Menu order and ROM selection

The sidebar shows cores with installed games in alphabetical order. The wheel wraps through the games in each core alphabetically. Choose **System** for RetroArch or Return to OutRun Supreme.

`GAMES/games.json` selects ROM files. Its entry order has no effect on the menu.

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

For the preconfigured FBNeo and MAME 2003 games, use **standalone (Full Non-Merged)** ROM sets. Each game needs **one ZIP** and no separate BIOS files. Keep the original ZIP filename and place it in the matching game folder on `GAMES`.

| ROM set | Example paths on GAMES |
|---|---|
| MAME 2003 (MAME 0.78) | `mame2003/Pole Position/polepos.zip`<br>`mame2003/Pole Position II/polepos2.zip` |
| FinalBurn Neo 1.0.0.03 ([build e1be567](https://github.com/libretro/FBNeo/tree/e1be567154d9257682073ab3c83c8869659a6736)) | `fbneo/Out Run (Rev B)/outrun.zip`<br>`fbneo/OutRunners (World)/orunners.zip` |

**If a game won’t start**, check the set version and folder above. Different sets can use the same ZIP name. Renaming a ZIP won’t change the files inside. Back up and move the old ZIPs out of that game’s folder before trying a replacement.

The optional [offline ZIP checker](BUILD.md#check-an-arcade-zip) lists missing or mismatched files without changing your games.

If your games already work, keep their ZIPs together. Older split sets can depend on companion files.

On Linux, run `sh copy-games.sh` from the GAMES drive. Put the ZIPs in one source folder and review the list before copying. The script skips existing nonempty files. See [the copy list](GAMES/copy-games.sh) for all supported filenames.

**Optional Pole Position sounds** — Both games share `pp2_17.wav` (explosion) and `pp2_18.wav` (tire screech). Put the two WAVs in `GAMES/samples/polepos/` or alongside your ZIPs in the copier’s source folder. Keep the game ZIPs intact. The sample files are not included in the image.

Press **left orange** to insert a coin. On two-speed games, push the shifter up for low and pull down for high. F1 Exhaust Note and OutRunners use separate downshift and upshift inputs.

- Press **right orange** for boost in Full Throttle, Chase H.Q. and Super Chase, or for the horn in Big Run.
- In **OutRunners**, right orange and the brake pedal operate the same brake. Red changes the music.
- In **Super Hang-On**, pull the shifter down for turbo at speed.

- **Crazy Taxi (NAOMI):** Put the unmodified split set `crzytaxi.zip` in `dreamcast/Crazy Taxi (NAOMI)/` and `naomi.zip` in `bios/` on GAMES. Keep both zipped. For Dreamcast, use `dreamcast/Crazy Taxi/crazytaxi.chd` instead.
- **Double Axle** — In the pre-race shop, turn the wheel to **NITRO** and press **Start** to buy a charge for $3,000. Select **EXIT** and press **Start**. During the race, press the **red shifter button** to use it. Use one unmodified `dblaxle.zip` in `mame2003/Double Axle/`. The older 0.78 set can lack some sounds.

## Custom work

A dump of the cabinet's NAND revealed an update hook in `/etc/init.d/rcS`. When the `sdcard_update` marker is present, the hook runs `sdcard_update.sh` from the SD card's fifth partition. This starts the menu without modifying the cabinet.

The cab's H616 board only has **256 MB of RAM**. The wheel menu exits before each game to free memory. RetroArch and selected cores are cross-compiled for the board's 32-bit ARM libraries. PPSSPP is tuned for the board.

A patch to RetroArch's Mali video driver lets you set the framebuffer resolution per game using RetroArch overrides. The menu returns to 1280×1024 when you exit a game.

**Flycast Lite** is a custom [Flycast](https://github.com/libretro/flycast/tree/8e4fa54) build compiled to use less memory than current releases. It adds support for MIL-CD images converted from CDI to CHD.

[Modified core sources and build instructions](sources/README.md) are included for FinalBurn Neo, the MAME 2003 derivative, Mupen64Plus-Next and Flycast Lite.

## Credits

Thanks to Mystery Encoder and Team Encoder for [Rad Mystery](https://team-encoder.com/RadMystery). Early builds used their S.A.M. menu and drew on their approach to per-game resolutions.

This independent project uses [RetroArch](https://www.retroarch.com/) and the emulator cores listed above, each under its own license. It isn't affiliated with Arcade1Up.
