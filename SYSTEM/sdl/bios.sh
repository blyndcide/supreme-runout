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
# NAOMI BIOS ZIPs vary in size. Only import a nonempty archive, once.
naomi=$root/roms/bios/naomi.zip
target=$root/flycast-lite/system/dc/naomi.zip
if [ -f "$naomi" ] && [ -s "$naomi" ] && [ ! -e "$target" ]; then
    size=$(wc -c < "$naomi")
    if [ "$size" -le 67108864 ] && [ "$(dd if="$naomi" bs=1 count=2 2>/dev/null)" = PK ]; then
        install_once naomi.zip flycast-lite/system/dc "$size"
    fi
fi
for bios in scph5500.bin scph5501.bin scph5502.bin; do
    install_once "$bios" system 524288
done