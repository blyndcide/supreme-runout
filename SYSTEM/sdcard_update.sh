#!/bin/sh
PATH=/sbin:/usr/sbin:/bin:/usr/bin
export PATH
export HOME=/mnt
export AUDIODEV=default2

# BEGIN optional diagnostics
LOG=/dev/null
if [ -f /mnt/enable-debug ]; then LOG=/mnt/retroarch.log; fi
# END optional diagnostics
: > "$LOG"

# Only compact images carry this marker. Never mount GAMES after an
# incomplete resize or while the kernel still sees the shorter partition.
if [ -f /mnt/expand.pending ]; then
  /mnt/first-boot --cabinet >> "$LOG" 2>&1 || exit 1
fi


# Seed /run/udev/data for libudev since udevd cannot open a netlink control socket on this kernel
mkdir -p /run/udev/data
for ev in /sys/class/input/event*; do
  [ -r "$ev/dev" ] || continue
  DEVNUM=$(cat "$ev/dev")
  NAME=""
  [ -r "$ev/device/name" ] && NAME=$(cat "$ev/device/name")
  ABS=""
  [ -r "$ev/device/capabilities/abs" ] && ABS=$(cat "$ev/device/capabilities/abs")
  KEY=""
  [ -r "$ev/device/capabilities/key" ] && KEY=$(cat "$ev/device/capabilities/key")

  DATA="/run/udev/data/c${DEVNUM}"
  {
    echo "E:ID_INPUT=1"
    if [ -n "$ABS" ] && [ "$ABS" != "0" ]; then
      echo "E:ID_INPUT_JOYSTICK=1"
    fi
    if [ "$NAME" != "sunxi-keyboard" ]; then
      case "$KEY" in
        *ffffffff*)
          echo "E:ID_INPUT_KEY=1"
          echo "E:ID_INPUT_KEYBOARD=1"
          ;;
        *)
          case "$NAME" in
            *Keyboard*|*keyboard*|*kbd*|*bte-key*)
              echo "E:ID_INPUT_KEY=1"
              echo "E:ID_INPUT_KEYBOARD=1"
              ;;
          esac
          ;;
      esac
    fi
  } > "$DATA"
  echo "udev-seed: c${DEVNUM} (${NAME})" >> "$LOG"
done

# Lock CPU frequency governor to performance for smooth N64/Dreamcast emulation
for g in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do
  [ -w "$g" ] && echo performance > "$g" 2>/dev/null
done
if [ "$LOG" != /dev/null ]; then
  if [ -r /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor ]; then
    echo "CPU governor: $(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor) @ $(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq 2>/dev/null) kHz" >> "$LOG"
  fi
fi

# Lock Mali GPU devfreq to highest available frequency and log GPU clocks + thermals
for df in /sys/class/devfreq/*; do
  [ -d "$df" ] || continue
  [ "$LOG" = /dev/null ] || AVAIL_GOV=$(cat "$df/available_governors" 2>/dev/null)
  AVAIL_FREQ=$(cat "$df/available_frequencies" 2>/dev/null)
  [ "$LOG" = /dev/null ] || echo "devfreq $(basename "$df") avail_gov=[$AVAIL_GOV] avail_freq=[$AVAIL_FREQ]" >> "$LOG"
  MAX_FREQ=""
  for f in $AVAIL_FREQ; do
    if [ -z "$MAX_FREQ" ] || [ "$f" -gt "$MAX_FREQ" ] 2>/dev/null; then
      MAX_FREQ="$f"
    fi
  done
  if [ -n "$MAX_FREQ" ] && [ -w "$df/min_freq" ]; then
    echo "$MAX_FREQ" > "$df/min_freq" 2>/dev/null
  fi
  [ -w "$df/governor" ] && echo performance > "$df/governor" 2>/dev/null
  [ "$LOG" = /dev/null ] || echo "devfreq $(basename "$df"): gov=$(cat "$df/governor" 2>/dev/null) min=$(cat "$df/min_freq" 2>/dev/null) cur=$(cat "$df/cur_freq" 2>/dev/null) max=$(cat "$df/max_freq" 2>/dev/null)" >> "$LOG"
done
if [ "$LOG" != /dev/null ]; then
  for tz in /sys/class/thermal/thermal_zone*; do
    [ -r "$tz/temp" ] || continue
    echo "thermal $(cat "$tz/type" 2>/dev/null): $(cat "$tz/temp" 2>/dev/null)" >> "$LOG"
  done
fi

# Enable 256 MiB LZ4 zram swap (fast in-RAM compressed swap, zero SD wear)
read -r old_swappiness < /proc/sys/vm/swappiness || old_swappiness=
read -r old_overcommit < /proc/sys/vm/overcommit_memory || old_overcommit=
ZRAM_ON=0
if [ -b /dev/zram0 ] && [ -w /sys/block/zram0/disksize ]; then
  echo 1 > /sys/block/zram0/reset 2>/dev/null
  echo lz4 > /sys/block/zram0/comp_algorithm 2>/dev/null || true
  echo 268435456 > /sys/block/zram0/disksize 2>/dev/null
  if mkswap /dev/zram0 >> "$LOG" 2>&1; then
    if swapon /dev/zram0 >> "$LOG" 2>&1; then
      ZRAM_ON=1
      [ -w /proc/sys/vm/swappiness ] && echo 100 > /proc/sys/vm/swappiness 2>/dev/null
      [ -w /proc/sys/vm/overcommit_memory ] && echo 1 > /proc/sys/vm/overcommit_memory 2>/dev/null
      [ "$LOG" = /dev/null ] || echo "zram enabled: 256MiB ($(cat /sys/block/zram0/comp_algorithm 2>/dev/null))" >> "$LOG"
    fi
  fi
fi
[ "$LOG" = /dev/null ] || cat /proc/swaps >> "$LOG" 2>/dev/null


# Start volume switch listener (bte-key emits KEY_VOLUMEUP=115 / KEY_VOLUMEDOWN=114)
VOL_PID=""
if [ -x /mnt/volkeys ]; then
  /mnt/volkeys >> "$LOG" 2>&1 &
  VOL_PID=$!
fi

chmod 755 /mnt/retroarch 2>/dev/null
mkdir -p /mnt/.config/retroarch && ln -sf /mnt/retroarch.cfg /mnt/.config/retroarch/retroarch.cfg
# BEGIN Supreme Runout: p1 holds only data. Keep the menu usable if FAT fails.
sync; echo 3 > /proc/sys/vm/drop_caches 2>/dev/null
# RetroArch writes ControlRemaps on FAT. Flush writes immediately; avoid atime writes on ROM reads.
if mount -t vfat -o rw,noatime,sync,nosuid,nodev,noexec,utf8 /dev/mmcblk0p1 /mnt/roms >> "$LOG" 2>&1 ||
  mount -t vfat -o rw,noatime,sync,nosuid,nodev,noexec /dev/mmcblk0p1 /mnt/roms >> "$LOG" 2>&1; then
  # A requested restart can delay this first writable mount until the next boot.
  notice="/mnt/roms/INSERT IN CABINET TO EXPAND STORAGE.txt"
  if [ -f /mnt/expand-notice.txt ] && [ ! -e /mnt/expand.pending ]; then
    if [ ! -e "$notice" ] || { cmp -s /mnt/expand-notice.txt "$notice" && rm "$notice"; }; then
      rm /mnt/expand-notice.txt
    fi
  fi
else
  mount -t vfat -o ro,nosuid,nodev,noexec /dev/mmcblk0p1 /mnt/roms >> "$LOG" 2>&1
fi
/bin/sh /mnt/sdl/bios.sh /mnt >> "$LOG" 2>&1
# Only park the idle stock settings volume. Never detach UBI or change root.
docs_parked=0
docs_state() {
  docs_seen=unknown
  docs_root=0
  docs_count=0
  docs_good=0
  [ -r /proc/mounts ] || return
  while read -r source point kind flags rest; do
    case "$point" in
      /) [ "$source:$kind:$flags" = '/dev/ubi0_4:ubifs:ro,noatime,nodiratime' ] && docs_root=1;;
      /game/docs)
        docs_count=$((docs_count+1))
        [ "$source:$kind:$flags" = '/dev/ubi0_5:ubifs:rw,noatime,nodiratime' ] && docs_good=1;;
      /game/docs/*) return;;
      *) [ "$source" != /dev/ubi0_5 ] || return;;
    esac
  done < /proc/mounts
  [ "$docs_root" = 1 ] || return
  if [ "$docs_count" = 0 ]; then docs_seen=absent
  elif [ "$docs_count:$docs_good" = 1:1 ]; then docs_seen=stock; fi
}
docs_restore() {
  [ "$docs_parked" = 1 ] || return 0
  for attempt in 1 2; do
    docs_state
    if [ "$docs_seen" = absent ]; then
      mount -t ubifs -o rw,noatime,nodiratime /dev/ubi0_5 /game/docs
      docs_state
    fi
    if [ "$docs_seen" = stock ]; then
      docs_parked=0
      return 0
    fi
    [ "$docs_seen" = absent ] || break
    [ "$attempt" = 2 ] || sleep 1
  done
  sync
  return 1
}
docs_suspend() {
  docs_state
  if [ "$docs_seen" != stock ] || [ ! -c /dev/ubi0_5 ] || [ ! -d /game/docs ] || [ -L /game/docs ]; then
    return
  fi
  sync
  trap 'trap "" HUP INT TERM; docs_restore' 0
  trap 'exit 1' HUP INT TERM
  docs_parked=1
  if ! umount /game/docs; then docs_parked=0; fi
  sync
}
docs_finish() {
  if ! docs_restore; then
    # Never send the stock program to an empty or wrong settings directory.
    exit 1
  fi
  trap - 0 HUP INT TERM
}
docs_suspend
if [ -x /mnt/sdl/menu ]; then
  /bin/sh /mnt/sdl/frontend.sh >> "$LOG" 2>&1
else
  /mnt/retroarch --config /mnt/retroarch.cfg >> "$LOG" 2>&1
fi
# END Supreme Runout
RC=$?
echo "retroarch exited with code $RC" >> "$LOG"
if [ "$LOG" != /dev/null ]; then
  echo "Post-run CPU freq: $(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq 2>/dev/null) kHz" >> "$LOG"
  for df in /sys/class/devfreq/*; do
    [ -d "$df" ] || continue
    echo "Post-run devfreq $(basename "$df"): cur=$(cat "$df/cur_freq" 2>/dev/null)" >> "$LOG"
  done
  for tz in /sys/class/thermal/thermal_zone*; do
    [ -r "$tz/temp" ] || continue
    echo "Post-run thermal $(cat "$tz/type" 2>/dev/null): $(cat "$tz/temp" 2>/dev/null)" >> "$LOG"
  done
  echo "Post-run swaps:" >> "$LOG"
  cat /proc/swaps >> "$LOG" 2>/dev/null
  grep -E '^(MemAvailable|SwapTotal|SwapFree):' /proc/meminfo >> "$LOG" 2>/dev/null
fi

if [ -n "$VOL_PID" ]; then
  kill "$VOL_PID" 2>/dev/null
fi

if [ "$ZRAM_ON" = 1 ]; then
  if swapoff /dev/zram0 >> "$LOG" 2>&1; then
    echo 1 > /sys/block/zram0/reset 2>/dev/null
  fi
  [ -z "$old_swappiness" ] || echo "$old_swappiness" > /proc/sys/vm/swappiness
  [ -z "$old_overcommit" ] || echo "$old_overcommit" > /proc/sys/vm/overcommit_memory
fi
docs_finish

fbset -fb /dev/fb0 -g 1280 1024 1280 2048 32 >> "$LOG" 2>&1
sync
cd /
umount /mnt/roms 2>/dev/null || umount -l /mnt/roms 2>/dev/null
umount /mnt 2>/dev/null || umount -l /mnt 2>/dev/null

if [ -f /game/start.sh ]; then
  cd /game
  ./start.sh &
fi
