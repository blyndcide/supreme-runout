#!/bin/sh
M=${TEST_ROOT:-/mnt}
R=${TEST_ROOT:-/run}
core=$1; mode=$2; rom=$M/roms/$3
if [ -z "$TEST_ROOT" ]; then sync; echo 3 > /proc/sys/vm/drop_caches 2>/dev/null; fi
set -- --config "$M/retroarch.cfg"
if [ "$core" = retroarch ]; then "$M/retroarch" "$@"; exit 0; fi
case $core in
 flycast-lite|ppsspp|fbneo|mame2003|pcsx_rearmed|mupen64plus_next) ;;
 *) exit 2 ;;
esac
file=$M/cores/${core}_libretro.so
extra=
if [ "$core" = flycast-lite ]; then
 L=$M/flycast-lite
 file=$L/flycast_libretro.so
 extra=$L/lite.cfg
 [ -r "$extra" ] || exit 2
fi
[ -r "$file" ] && [ -r "$rom" ] || exit 2
case $mode in
 low) w=640; h=512;; mid) w=800; h=640;; native) w=0;; *) exit 2;;
esac
if [ "$w" != 0 ]; then
 # RetroArch applies the requested framebuffer mode before EGL starts.
 { if [ -n "$extra" ]; then cat "$extra"; fi; printf '\nvideo_fullscreen_x = "%s"\nvideo_fullscreen_y = "%s"\nconfig_save_on_exit = "false"\n' "$w" "$h"; } > "$R/openroad.cfg"
 extra=$R/openroad.cfg
fi
[ -z "$extra" ] || set -- "$@" --appendconfig "$extra"
"$M/retroarch" "$@" -L "$file" "$rom"
echo "Game exit: $?" >&2
exit 0