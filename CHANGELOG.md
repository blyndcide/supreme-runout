# Supreme Runout changelog

## Unreleased

- In Cruis’n World, pull the shifter down to zoom back out after pressing red. The shifter still navigates menus and yellow Music changes the radio station.
- Burnout Legends (US) uses simpler lighting and texture shaders. PPSSPP can compile 48 known shader combinations at startup to reduce hitches around race starts and crashes.
- Gas and brake now use the full meter in Controls check. The raw readings and in-game controls are unchanged.
- Centered game titles under the cover and made the red shifter button easier to distinguish from the orange buttons. System opens without scanning the SD card for free space.
- In Toy Story Racer on PlayStation, red now chooses New Game and gas chooses 1 Player. Triangle and Circle are both on buttons.
- Dreamcast Crazy Taxi now matches NAOMI with red for camera changes, shifter up for Drive and down for Reverse. Tap red to cycle through first-person, TV and chase views. In Dreamcast menus, left orange moves down, Music moves up and right orange selects.
- Moved menu selection off the shifter in ten more [Dreamcast games](CONTROLS.md#dreamcast-menus) and the Dreamcast disc default. Move the highlight with the shifter, press red to select and left orange to go back.
- All Dreamcast presets now show which control sends A. The launch guide marks the exit and remap shortcuts as available in game only.
- Added seven default racing layouts for games without presets. Flycast arcade ZIPs get a coin button, Dreamcast discs get console controls and the launch guide shows the controller buttons. All 156 reviewed games keep their own layouts.
- Reviewed all 156 games against the Ridge Racer and OutRun controls workbook. The launch guide shows each game's shifter and button actions, including a separate Music row when used.
- Fixed Road Rash 64 combat. Push the shifter up to kick, tap down to punch or hold down to swing a weapon. Red does a wheelie and confirms menu choices.
- Added checks for accidental duplicate assignments, including different RetroPad buttons that send the same neGcon input.
- Using Music + Start to leave RetroArch’s Port 1 Controls now preserves the highlighted assignment.
- Faster Than Speed can reuse up to 32 MiB of cartridge data on the SD card to reduce zRAM use. The first launch creates the cache.
- Cruis’n Exotica now sees a single controller so it can start without waiting for extra players. The Dreamcast Crazy Taxi and PSP Burnout Legends guides explain the first save prompts.
- RetroArch releases a duplicate cartridge buffer after loading an N64 game. The buffer held 4 to 32 MiB for the configured titles.
- Fixed distant scenery hiding the road in South Park Rally on Nintendo 64.
- Added an optional offline checker for the 25 standalone FBNeo and MAME 2003 ZIPs.
- Added an animated startup screen, a 1280 × 1024 game selector with cover transitions, clearer first-boot progress and a live input check under System.
- Added control guides and in-game shortcuts for 156 presets. Press Start to continue or left orange to go back. Attract mode continues automatically. Games you add can display the current RetroPad bindings.
- Fixed wheel navigation across groups, stopped repeating on a single title and limited the memory used by custom covers.
- Removed the original PlayStation Destruction Derby and Bomberman Fantasy Race presets because analog steering did not work in driving tests. Destruction Derby 64 and Destruction Derby Raw remain available.
- Added left and right menu navigation in eight PlayStation games and Drive and Reverse buttons in Road & Track Presents The Need for Speed.
- Restored analog pedals in Test Drive 6, TNN Motorsports HardCore TR, NASCAR 98 and Hot Wheels Turbo Racing on PlayStation.
- Aligned the pedals for Extreme-G, XG2, Road Rash 64, South Park Rally on N64, Chocobo Racing and the original PlayStation Need for Speed. Both Atomiswave games use up for low and down for high. Right orange boosts in Faster Than Speed.
- Reduced Flycast’s compiler memory use and eliminated 18 MiB of empty code buffers from the core file. Kept all 43 precompiled shaders. Reduced graphics submissions and disc decoding work and fixed two failures when memory is low.
- Reduced memory and CPU use in several MAME 2003 racers, including Double Axle and Super Chase. The volume listener now ignores devices that only send driving inputs.
- Fixed black tracks in Polaris SnoCross and Top Gear Hyper-Bike, restored the red camera button in California Speed and included the matching PPSSPP vector math tables.
- Added an optional [CHD conversion tool](BUILD.md#optional-chd-conversion) that verifies each replacement before overwriting the old file.
- Reduced drawing work in Full Throttle and Big Run, and sped up Nintendo 64 texture conversion.
- Pole Position and Pole Position II can share optional explosion and tire screech WAVs in `GAMES/samples/polepos/`. The copier installs both files when available.

## 1.12

- The arcade copier now uses one Full Non-Merged ZIP per game. Pole Position uses `polepos.zip` and Pole Position II uses `polepos2.zip`. Existing split sets still work with their companion files.
- Precalibrated the wheel and pedals for Faster Than Speed and Maximum Speed on new images.
- Extended the N64 memory and graphics optimizations to all games. N64 now requests 96 ms of audio buffering and can skip a draw when audio runs low.
- Reduced draw calls in Excitebike 64 and other N64 games by grouping triangles that use the same color.
- Added fixed shader lists for the remaining 46 N64 titles. Ridge Racer 64 joins Cruis’n World, Cruis’n Exotica and Mario Kart 64 with compiled Mali shaders. The cabinet prepares the other games’ shaders on first launch and reuses them on later launches.
- Removed the Dreamcast version of Wacky Races from the preset list because of persistent audio and video stutter. The PlayStation version is still available.
- Removed Test Drive Le Mans from the Dreamcast presets because the in-race audio issues persisted.
- Toy Racer and Vanishing Point now finish drawing the scene before showing the status strip or menu banner. This prevents a moving strip from leaving the rest of the picture frozen.
- Accelerated movie color conversion on ARM for intros such as Vanishing Point.
- Mapped pickup use, pickup selection and race item throws in South Park Rally on Dreamcast. Enabled adaptive drawing and a 96 ms audio buffer for this game.
- Sonic R now uses short steering presses for gentle corrections and holds the turn at full lock. Its brake and jump controls are unchanged.
- In Jambo! Safari, right orange now throws the rope without pausing the game. The shifter still throws and pulls the rope.
- Fixed dark wedges in the spray behind the boat in Hydro Thunder on Dreamcast.
- Added adaptive drawing and a 96 ms audio buffer for 4 Wheel Thunder, F1 World Grand Prix II, Ferrari F355 Challenge, Faster Than Speed and Tokyo Xtreme Racer 2. Flycast can skip a draw when the sound buffer runs low.
- Reduced cartridge memory use in Faster Than Speed and Maximum Speed. Both now preload the shared 43 shaders. Faster Than Speed also prepares six additional effects in memory at startup.
- Fixed overly sensitive steering in Hot Chase. Tight turns now use most of the wheel’s travel.
- Reduced steering sensitivity in Pole Position and Pole Position II. Other dial games keep their existing turn speeds.
- Enabled Double Axle’s faster background rendering and adaptive frame pacing for Super Chase. Its audio preset now uses a 30 kHz sample rate and a 96 ms buffer.
- Power Drift splits sprite rendering and rotation between two threads at native resolution. Slip Stream spends less CPU time scanning inactive menu entries. Both request a larger audio buffer to help prevent brief dropouts.
- Removed stacked steering deadzones for the 14 FinalBurn Neo presets. The wheel now uses the cabinet's configured center gain and deadzone.
- FinalBurn Neo now defaults to 16-bit video and skips individual draws when audio runs low. OutRunners and Rad Rally retain their existing frame pacing. Accelerated System 32 rendering for F1 Exhaust Note and Slip Stream and reduced CPU work in F1 Exhaust Note's wait loop.
- Added Super Off Road, Championship Sprint, Spy Hunter II and World Grand Prix for testing. Enabled analog steering in World Grand Prix and sequential shifting in Spy Hunter II.
- Added 46 N64 games, Jambo! Safari on NAOMI and two Atomiswave racers for cabinet testing. Added artwork, copier entries and Atomiswave BIOS import.
- Added a sidebar with an icon for each core. Shift up or down to switch cores and turn the wheel to browse games. Both lists are alphabetical. RetroArch and Return to OutRun Supreme are under System.
- The loading screen now shows how to exit and remap controls with animated cabinet buttons.
- Enlarged the cover area from 642 × 586 to 1,000 × 752 pixels and rebuilt the original 107 covers at the larger size.
- Updated steering across all games with 0.60 center gain and a 2% wheel deadzone. Full lock and pedal response are unchanged.

## 1.11

- Updated artwork for all 107 presets using The Cover Project and LaunchBox. 101 games show both the front and back, and six show the front only.
- Documented PlayStation reverse controls and arcade controls in the README.

- Added analog steering presets and copy script support for Big Run, F1 Exhaust Note, Full Throttle, Hang-On, Hang-On Jr, Hot Chase, Konami GT, Power Drift, Slip Stream, Super Hang-On, Suzuka 8 Hours, Super Chase and WEC Le Mans 24.
- Eight more arcade games now remember low or high gear when the shifter returns to center. High gear no longer activates Service in Power Drift or Slip Stream.

## 1.10

- Adjusting the volume or muting audio during an attract game keeps the ten-minute rotation running.

## 1.09

- Added attract mode. Press the yellow Music button on the selector to toggle it. After one idle minute, a random game starts and switches every ten minutes until someone takes over. The card remembers your choice.
- Reduced memory use during play by switching the startup script to BusyBox ash and removing two extra shells. The attract mode watcher exits as soon as a player takes over.
- Removed launcher diagnostics and file logging.
- Added an SD card check before startup writes and tests for restoring the cabinet’s stock settings volume.
- In Crazy Taxi’s NAOMI System Menu, you can now keep both orange buttons held and tap the brake once per menu item. Release the buttons and press Start to select.

## 1.08

- The red shifter button now cycles through pause menu choices in Crazy Taxi on Dreamcast.
- Reduced memory use and unnecessary graphics work in all seven configured Nintendo 64 games.
- Removed support for Cruis’n USA because persistent slowdown and stuttering made it difficult to play on the cabinet.
- Fixed horizontal gaps in the California Speed logo and race timer.
- Increased the audio buffer for Cruis’n World and Exotica and added adaptive frame skipping when audio runs low. World gets extra help during race starts.
- Renamed the PlayStation menu entry from Racing to Racing (A1 Games). The disc filename stays the same.
- Restored the default N64 CPU timing for Cruis'n World to address slow racing.
- Flycast Lite now ships with 43 shaders precompiled on the cabinet. Every Dreamcast and NAOMI game loads the same set, including effects used by Sonic R and F355. Flycast and the seven configured Nintendo 64 games use fixed shader sets and no longer save new shader keys after play.

## 1.07

- The flashable image is now 1,540 MiB, down from 28,000 MiB. It fits SD cards from 2 GB to 512 GB.
- On first boot, the cabinet expands `GAMES` to fill the remaining space. The setup screen shows progress and the resulting capacity. Keep the cabinet on until setup finishes and restart only if prompted.
- You can add games before setup using the initial 510 MiB of free space. They stay in place during expansion. The instruction file on `GAMES` disappears after setup unless you edited it.

Existing cards keep their original layout. Back up both partitions before reflashing, including your games, BIOS files, saves, remaps and overrides.

## 1.06

- Control changes now save automatically for the current game when you exit normally, including games you add yourself.
- Back up and share controls and settings from `ControlRemaps` and `GameOverrides` on the Windows-visible `GAMES` drive. Save overrides manually from the Quick Menu.
- Added a preset for the Dreamcast port of Sonic R. Use the red shifter button to jump and the brake pedal to brake without turning. Steering sensitivity stays at the default.
- The loading screen animates the button presses for returning to the game selector.

## 1.05

The loading screen now shows how to return to the game selector: hold the yellow button and tap the left orange button twice within three seconds.

**Crazy Taxi** is the only supported NAOMI game. Put the unmodified split-set `crzytaxi.zip` in `GAMES/dreamcast/Crazy Taxi (NAOMI)/` and `naomi.zip` in `GAMES/bios/`. Keep both zipped. The copy script recognizes both names. The Dreamcast version stays in `GAMES/dreamcast/Crazy Taxi/` as `crazytaxi.chd`. Use the exact folder and file names for the arcade memory settings and controls.

- In Dreamcast Crazy Taxi, push the shifter up for Drive and down for Reverse. On NAOMI, hold both orange buttons and Start for two seconds for Test, or both orange buttons and the brake for Service.
- Flycast Lite preloads 40 shared shader programs compiled on the Supreme cabinet. New effects can still cause a first-use hitch. Quitting normally saves up to eight additional shader IDs for future launches. Incompatible binaries fall back to compilation.
- The arcade version creates its own local cache from your ROM on first launch. Neither this cache nor the game and BIOS files are distributed.

## 1.04

OutRunners and Rad Rally use a faster System 32 renderer. Double Axle has smoother audio and supports two ROM revisions. The performance logger has been removed.

- **Double Axle:** Put one unmodified `dblaxle.zip` in `GAMES/mame2003/Double Axle/`. The newer parent set includes the complete sound data and plays a little differently. The older 0.78 set still works but can have missing sounds. No separate sound file is needed.
- **Pole Position I and II:** For split sets, keep the companion `polepos1.zip` beside the selected game ZIP. Don't merge or rename the archives.
- **Two-speed shifter:** On supported arcade games, push up for low and pull down for high. Returning to center keeps the selected gear. OutRunners uses separate shift inputs.
