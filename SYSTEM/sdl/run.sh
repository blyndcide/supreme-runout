#!/bin/sh
M=${TEST_ROOT:-/mnt}
R=${TEST_ROOT:-/run}
core=$1; mode=$2; rom=$M/roms/$3
if [ -z "$TEST_ROOT" ]; then sync; echo 3 > /proc/sys/vm/drop_caches 2>/dev/null; fi
set -- --config "$M/retroarch.cfg"
unset RUNOUT_N64_GAME RUNOUT_VERIFY_CACHE RUNOUT_PRECOMPILE NAOMI_BOOT_CACHE NAOMI_COLD_CACHE FLYCAST_PROFILE_DIR
if [ "$core" = retroarch ]; then exec "$M/retroarch" "$@"; fi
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
if [ "$w" != 0 ] || [ "$core" = mupen64plus_next ]; then
 # Apply display and audio settings before RetroArch opens the devices.
 {
   if [ -n "$extra" ]; then cat "$extra"; fi
   if [ "$w" != 0 ]; then printf '\nvideo_fullscreen_x = "%s"\nvideo_fullscreen_y = "%s"\n' "$w" "$h"; fi
   if [ "$core" = mupen64plus_next ]; then printf 'audio_latency = "96"\n'; fi
   printf 'config_save_on_exit = "false"\n'
 } > "$R/openroad.cfg"
 extra=$R/openroad.cfg
fi
if [ "$core" = mupen64plus_next ]; then
  export RUNOUT_N64_GAME="${rom##*/}"
  # Keep the supplied Mali caches. Other titles can cache a fixed
  # key list at startup if one exists for the ROM's internal title.
  case "${rom##*/}" in
    crusnwrld.z64|crusnext.z64|mk64.z64|rr64.z64) ;;
    *) export RUNOUT_PRECOMPILE=1 ;;
  esac
fi
if [ "$core" = flycast-lite ]; then
  export FLYCAST_PROFILE_DIR="$L/shader-pool"
  if [ "$rom" = "$M/roms/dreamcast/Crazy Taxi (NAOMI)/crzytaxi.zip" ]; then
    export NAOMI_COLD_CACHE="$L/taxi-cold.v1"
    export NAOMI_BOOT_CACHE="$L/taxi-boot.v1"
    opt=$R/naomi-640x480.opt
    cfg=$R/naomi-640x480.cfg
    if sed 's/^reicast_internal_resolution = .*/reicast_internal_resolution = "640x480"/' "$M/config/FlycastLite/FlycastLite.opt" > "$opt" &&
      grep -q '^reicast_internal_resolution = "640x480"' "$opt" && {
        cat "$L/lite.cfg" &&
        printf '\nvideo_fullscreen_x = "1280"\nvideo_fullscreen_y = "1024"\n' &&
        printf 'global_core_options = "true"\ngame_specific_options = "false"\ncore_options_path = "%s"\n' "$opt"
      } > "$cfg"; then extra=$cfg; fi
  elif [ "$rom" = "$M/roms/dreamcast/Faster Than Speed (Atomiswave)/ftspeed.zip" ]; then
    export NAOMI_BOOT_CACHE="$L/ftspeed-boot.v1"
  fi
fi
[ -z "$extra" ] || set -- "$@" --appendconfig "$extra"
exec "$M/retroarch" "$@" -L "$file" "$rom"
