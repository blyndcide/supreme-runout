#!/bin/sh
# Sourced by sdcard_update.sh. Return to its cleanup path on every exit.
run_selector() {
 cd /mnt/sdl || return 1
 unset TEST_ROOT
 errors=0
 next=
 while :; do
  fbset -fb /dev/fb0 -g 1280 1024 1280 2048 32
  ./menu "$next"
  rc=$?
  next=
  case "$rc" in
   10) return 0;;
   11)
    errors=0
    IFS='|' read -r launch core mode rom < /run/openroad-launch || continue
    if [ "$launch" = demo ]; then
     # Reap the watcher on takeover, then wait only for the game.
     /bin/sh ./run.sh "$core" "$mode" "$rom" &
     game=$!
     ./demo "$game"
     timer=$?
     if [ "$timer" = 11 ]; then
      kill -TERM "$game" 2>/dev/null || timer=0
     fi
     wait "$game"
     rc=$?
     if [ "$timer" = 11 ] && [ "$rc" = 0 ]; then next=--rotate; fi
    else
     /bin/sh ./run.sh "$core" "$mode" "$rom"
    fi
    sync;;
   0) errors=0;;
   *)
    errors=$((errors+1))
    if [ "$errors" -ge 2 ]; then
     /mnt/retroarch --config /mnt/retroarch.cfg
     return 0
    fi
    sleep 1;;
  esac
 done
}
run_selector
