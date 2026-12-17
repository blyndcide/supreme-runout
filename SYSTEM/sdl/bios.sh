#!/bin/sh
# Import only known firmware files, never replace writable flash on reboot.
root=${1:-/mnt}
install_once() {
    src=$root/roms/bios/$1
    dst=$root/$2/$1
    [ -f "$src" ] && [ ! -e "$dst" ] || return 0
    [ "$(wc -c < "$src")" -eq "$3" ] || return 0
    cp "$src" "$dst.new" && mv "$dst.new" "$dst"
}
install_once dc_boot.bin flycast-lite/system/dc 2097152
install_once dc_flash.bin flycast-lite/system/dc 131072
for bios in scph5500.bin scph5501.bin scph5502.bin; do
    install_once "$bios" system 524288
done