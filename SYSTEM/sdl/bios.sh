#!/bin/sh
# Import known firmware and link optional arcade samples.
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
# Arcade firmware ZIPs vary in size. Preserve installed copies.
for archive in naomi.zip awbios.zip; do
    source_file=$root/roms/bios/$archive
    target=$root/flycast-lite/system/dc/$archive
    [ -f "$source_file" ] && [ -s "$source_file" ] && [ ! -e "$target" ] || continue
    size=$(wc -c < "$source_file")
    if [ "$size" -le 67108864 ] && [ "$(dd if="$source_file" bs=1 count=2 2>/dev/null)" = PK ]; then
        install_once "$archive" flycast-lite/system/dc "$size"
    fi
done
for bios in scph5500.bin scph5501.bin scph5502.bin; do
    install_once "$bios" system 524288
done

# Both Pole Position drivers look under the first game's sample name.
samples=$root/system/mame2003/samples/polepos
for wav in pp2_17.wav pp2_18.wav; do
    src=$root/roms/samples/polepos/$wav
    [ -s "$src" ] && [ ! -e "$samples/$wav" ] && [ ! -L "$samples/$wav" ] || continue
    mkdir -p "$samples" && ln -s "$src" "$samples/$wav"
done
