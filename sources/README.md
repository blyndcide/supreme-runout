# Modified libretro cores

These are the source trees used to build the Supreme Runout ARM cores, **with the changes already applied**. Use the archives to build, or read the separate patches to see just our changes. They aren't needed on the SD card.

| Source | Upstream base | Local changes |
| --- | --- | --- |
| [FinalBurn Neo](fbneo.tar.gz) | [e1be567](https://github.com/libretro/FBNeo/tree/e1be567154d9257682073ab3c83c8869659a6736) | [Shifter inputs, System 32 rendering, CPU polling and frame pacing](../patches/fbneo.patch) |
| [Supreme Runout Arcade 0.78](mame2003.tar.gz) | [MAME 2003, 6db8b53](https://github.com/libretro/mame2003-libretro/tree/6db8b53904ec210b09f998b9e2299d650c6d7614) | [Cabinet inputs, split Pole Position sets, Double Axle ROM revisions, tile rendering and frame pacing](../patches/mame2003.patch) |
| [Flycast Lite](flycast.tar.gz) | [8e4fa54](https://github.com/libretro/flycast/tree/8e4fa54e26232d6d54d3b0adca163ae7e617b9bd) | [MIL-CD CHDs, separate settings, sparse cartridge loading, cabinet controls and a shared read-only GLES shader pool](../patches/flycast.patch) |
| [Mupen64Plus-Next](mupen64plus_next.tar.gz) | [8623e49](https://github.com/libretro/mupen64plus-libretro-nx/tree/8623e490a8773fcb6c10f424cebbdb0ac44e88ea) | [ARM cabinet support, fixed shaders, memory and rendering optimizations, and adaptive N64 drawing](../patches/mupen64plus_next.patch) |

These are unofficial derivatives. The arcade core retains the `MAME 2003 (0.78)` RetroArch settings key so existing controls and overrides load. Keep the matching core settings in `SYSTEM/config`, control remaps in `GAMES/ControlRemaps` and per-game overrides in `GAMES/GameOverrides`. No game archives are changed.

For game ZIPs and version requirements, see [Arcade ROM sets](../README.md#arcade-games). The [compatibility notes](../BUILD.md#arcade-rom-compatibility) explain how to check the files inside each ZIP.

## Cross-compile on Linux

Install GNU Make, a host C/C++ compiler, Perl, Python 3 and an ARM Linux hard-float toolchain (tested with GCC 8.3). Flycast Lite and Mupen64Plus-Next also need the cabinet development sysroot with Mali headers and `usr/lib/libmali.so`. Set `BOARD_SYSROOT` to its absolute path. Start in the repository root, using an empty work directory outside the checkout:

```sh
set -e
src="$PWD/sources"
(cd "$src" && sha256sum -c SHA256SUMS)
export CROSS_COMPILE=arm-linux-gnueabihf-   # or absolute tool prefix ending in -
export JOBS=4
work=$(mktemp -d)
cd "$work"
for core in fbneo mame2003 flycast mupen64plus_next; do
    tar -xzf "$src/$core.tar.gz"
    bash "$src/build-core.sh" "$core"
done
printf 'Built cores in %s\n' "$work"
```

Use `fbneo_libretro.so`, `mame2003_libretro.so` and `mupen64plus_next_libretro.so` in `runtime/cores/` and `flycast_libretro.so` in `runtime/flycast-lite/`. Follow [BUILD.md](../BUILD.md) to update the runtime manifest. The image builder does not install the source archives.

The snapshots contain the tracked upstream sources and build files, not local build outputs. FBNeo omits `projectfiles/`, `src/dep/mingw/`, `dats/`, `fba.chm` and `fbahelpfilesrc/` (other platforms, databases and help). Flycast omits `WorkDir/` runtime data. The ARM builds do not need them.

Retain upstream notices and individual file licenses. See [FBNeo](../runtime/licenses/fbneo.txt), [MAME 2003](../runtime/licenses/mame2003.txt) and [Flycast](../runtime/licenses/flycast-lite.txt). FBNeo and MAME 2003 restrict commercial use. FBNeo also prohibits soliciting donations for projects using its code.
