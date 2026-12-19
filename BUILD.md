# Building Supreme Runout

## Build the SD image

On Linux, install Git, GNU Make, Python 3.11+, util-linux (`sfdisk`, packaged as `fdisk` on Debian), mtools, dosfstools, fakeroot and e2fsprogs 1.47+. Use a filesystem that supports sparse files and hard links, such as ext4. No SD card, mounts or root access needed.

```sh
git clone git@github.com:blyndcide/supreme-runout.git
cd supreme-runout
make image
```

Flash `build/supreme-runout.img` to a 32 GB or larger card. The image is 28,000 MiB and does not expand on larger cards. Move it aside before rebuilding. Never run the cabinet boot script on a desktop.

The builder uses the Git index for SYSTEM settings, scripts, `GAMES/games.json` and optional `GAMES/<system>/<game>/cover.jpg` files. Stage intentional edits first. It checks the staged files in `runtime/` against `runtime.sha256`, creates both filesystems from scratch, checks them, then reads back the partition table, catalog and every SYSTEM file. Untracked games, BIOS files, art and saves are not inputs. Filesystem IDs and timestamps can differ between builds.

This assembles prebuilt ARM binaries, **not** a source rebuild. `make cabinet` alone does not update the pinned menu. To update the runtime, stage the reviewed binaries and licenses under `runtime/` (use `git add -f` for new files only), then update and stage `runtime.sha256`. Paths in the manifest are relative to `runtime/`. Check them with `(cd runtime && sha256sum -c ../runtime.sha256)`.

## Developer tests

Run `make test` on Linux with GNU Make, a C++17 compiler, Python 3, curl and sha256sum. It downloads the pinned [nlohmann/json](https://github.com/nlohmann/json/tree/v3.11.3) header (MIT), checks its hash and tests game discovery and launch arguments without ROMs.

## Cabinet binaries

Use an ARM hard-float toolchain (tested with GCC 8.3), SDL2, SDL2_image, SDL2_ttf and ALSA. Set `BOARD_SYSROOT` to the target development tree and `LIBROOT` to the matching runtime root if separate. Both use `usr/` beneath the root. Set `CROSS_COMPILE` to the compiler prefix including the trailing hyphen.

`make cabinet` builds `build/menu` and `build/volkeys`. Install them as `SYSTEM/sdl/menu` and `SYSTEM/volkeys`. Supply a licensed TrueType font as `SYSTEM/sdl/menu.ttf` (tested with DejaVu Sans Condensed).

## Emulator sources and patches

The release builds of FBNeo, Supreme Runout Arcade 0.78 (based on MAME 2003) and Flycast Lite come from the [modified source archives](sources/README.md). Those archives already include the patches. To start from upstream instead:

Apply each patch with `git apply` in a clean checkout of the linked revision. Retain upstream notices and license terms.

- [FBNeo](https://github.com/libretro/FBNeo/tree/e1be567154d9257682073ab3c83c8869659a6736): `patches/fbneo.patch` adds separate low and high inputs, faster System 32 rendering and CPU paths, and adaptive drawing for Rad Rally. Build the libretro target in `src/burner/libretro` with `platform=rpi3 USE_CYCLONE=0`.
- [MAME 2003](https://github.com/libretro/mame2003-libretro/tree/6db8b53904ec210b09f998b9e2299d650c6d7614): `patches/mame2003.patch` adds cabinet controls, Double Axle rendering and sound improvements, and checks `polepos1.zip` for missing Pole Position files without rewriting archives. Build with `platform=rpi3`.

Keep the matching game remaps with both cores. Lever up selects low and down selects high. OutRunners uses its own shift buttons.

- [RetroArch](https://github.com/libretro/RetroArch/tree/d9b9d6edd114627615f8de2844e45d76a63d41f7): `patches/retroarch.patch` adds Mali framebuffer overrides.
- [Flycast](https://github.com/libretro/flycast/tree/8e4fa54e26232d6d54d3b0adca163ae7e617b9bd): `patches/flycast.patch` adds two-session MIL-CD support and a separate core name. Set `FLYCAST_SRC` to the patched checkout and run `./build-flycast.sh` with the above toolchain and target libmali. Install the resulting `flycast_libretro.so` from the parent of the checkout in `SYSTEM/flycast-lite/`.
- [PPSSPP](https://github.com/hrydgard/ppsspp/tree/f693ca18084e0860948d8d0312bce69a0c85d01f): `patches/ppsspp.patch` includes ARM compatibility, shader cache and rendering fixes and additional CPU clocks.

## Layout

`GAMES` maps to FAT32 partition 1. `SYSTEM` maps to ext4 logical partition 5, mounted at `/mnt`. Preserve the empty `sdcard_update` marker and executable script. Create the `roms` mount point and writable save and state directories, including the separate Flycast Lite directories. The builder supplies the runtime. Users add their own firmware under `GAMES/bios/` (see README). Flycast Lite uses `SYSTEM/flycast-lite/system/dc/dc_boot.bin` if present and ReIOS otherwise.

The pinned runtime uses PPSSPP v1.17.1, not the experimental PPSSPP patch above. PSP flash fonts are omitted. Review noncommercial restrictions (including FBNeo and MAME 2003) before publishing the repository.

The SD image belongs in GitHub Releases, not in this repository. Build it from a clean filesystem, not a used card. Confirm redistribution rights for cover art before publishing. Review component licenses and package required notices and corresponding source before distribution.