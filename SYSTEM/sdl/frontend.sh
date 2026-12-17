#!/bin/sh
cd /mnt/sdl || exit 1
unset TEST_ROOT
errors=0
while :; do
 fbset -fb /dev/fb0 -g 1280 1024 1280 2048 32
 ./menu
 rc=$?
 sync
 case "$rc" in
  10) exit 0;;
  0) errors=0;;
  *) errors=$((errors+1)); if [ "$errors" -ge 2 ]; then /mnt/retroarch --config /mnt/retroarch.cfg; exit 0; fi; sleep 1;;
 esac
done
