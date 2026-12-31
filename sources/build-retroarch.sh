#!/bin/bash
# Run inside a clean RetroArch d9b9d6e tree with patches/retroarch.patch applied.
set -euo pipefail
if ! grep -q runout_axis input/drivers_joypad/udev_joypad.c ||
   ! grep -q runout_release_n64_rom tasks/task_content.c; then
    echo "Apply patches/retroarch.patch to a clean d9b9d6e tree first." >&2
    exit 1
fi
: "${LIBROOT:?Set LIBROOT}" "${QEMU_ARM:?Set QEMU_ARM}"
s=${BOARD_SYSROOT:?Set BOARD_SYSROOT}/usr
export PKG_CONFIG_SYSROOT_DIR="$BOARD_SYSROOT"
export PKG_CONFIG_LIBDIR="$s/lib/pkgconfig"
unset PKG_CONFIG_PATH
# Use the upstream revision date in the version string.
export SOURCE_DATE_EPOCH=1797197429
export LC_ALL=C TZ=UTC
export CFLAGS="-O2 -mcpu=cortex-a53 -mfpu=neon-fp-armv8 -mfloat-abi=hard -I$s/include"
export LDFLAGS="-L$s/lib -Wl,-rpath-link,$s/lib"
required=(MALI_FBDEV MENU OPENGLES3 EGL NEON UDEV ALSA DYNAMIC ZLIB THREADS)
extra=()
test "$#" -le 1 || { echo "Usage: build-retroarch.sh [--lite]" >&2; exit 2; }
case "${1:-}" in
    "") output=retroarch-cabinet
        required+=(CHEEVOS LANGEXTRA NETWORKING REWIND RUNAHEAD) ;;
    --lite)
        output=retroarch-lite
        CFLAGS+=" -ffunction-sections -fdata-sections"
        LDFLAGS+=" -Wl,--gc-sections"
        extra=(--disable-networking --disable-online_updater --disable-discord --disable-cheevos --disable-mcp
            --disable-microphone --disable-langextra --disable-rewind --disable-runahead --disable-bsv_movie
            --disable-modeline --disable-cdrom --disable-parport --disable-blissbox --disable-translate) ;;
    *) echo "Usage: build-retroarch.sh [--lite]" >&2; exit 2 ;;
esac
export CXXFLAGS="$CFLAGS"
./configure --host=arm-linux-gnueabihf --prefix=/usr \
    --enable-opengles --enable-opengles3 --enable-opengles3_1 --enable-opengles3_2 --enable-egl \
    --enable-mali_fbdev --disable-sdl --disable-sdl2 --enable-alsa --enable-udev --enable-zlib \
    --enable-neon --enable-floathard --enable-threads --disable-opengl --disable-opengl_core --disable-vulkan \
    --disable-x11 --disable-wayland --disable-kms --disable-pulse --disable-jack --disable-oss --disable-ffmpeg --disable-qt \
    --disable-dbus --disable-ssl --disable-systemd --disable-freetype --disable-libusb --disable-hid --disable-bluetooth \
    "${extra[@]}"
for feature in "${required[@]}"; do
    grep -q "^#define HAVE_${feature} 1" config.h || { echo "Missing $feature" >&2; exit 1; }
done
# The vendor Mali DSO references versioned libstdc++ symbols. The board
# runtime exports them unversioned. Check every binding with that loader.
make -j"${JOBS:-4}" GIT_VERSION=d9b9d6e EGL_LIBS="-L$s/lib -lEGL -Wl,--allow-shlib-undefined,--no-as-needed -lmali -lstdc++"
arm-linux-gnueabihf-strip -o "$output" retroarch
"$QEMU_ARM" -L "$LIBROOT" -E "LD_LIBRARY_PATH=$LIBROOT/lib:$LIBROOT/usr/lib" \
    -E LD_BIND_NOW=1 "./$output" --version
