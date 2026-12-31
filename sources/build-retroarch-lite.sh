#!/bin/bash
# Run from a clean RetroArch d9b9d6e tree with patches/retroarch.patch already applied.
set -eu
test -f input/drivers_joypad/udev_joypad.c && grep -q runout_axis input/drivers_joypad/udev_joypad.c || {
    echo "Apply patches/retroarch.patch to a clean d9b9d6e tree first." >&2
    exit 1
}
: "${LIBROOT:?Set LIBROOT}" "${QEMU_ARM:?Set QEMU_ARM}"
s=${BOARD_SYSROOT:?Set BOARD_SYSROOT}/usr
export PKG_CONFIG_SYSROOT_DIR="$BOARD_SYSROOT"
export PKG_CONFIG_LIBDIR="$s/lib/pkgconfig"
unset PKG_CONFIG_PATH
export CFLAGS="-O2 -ffunction-sections -fdata-sections -mcpu=cortex-a53 -mfpu=neon-fp-armv8 -mfloat-abi=hard -I$s/include"
export CXXFLAGS="$CFLAGS"
export LDFLAGS="-L$s/lib -Wl,-rpath-link,$s/lib -Wl,--gc-sections"
./configure --host=arm-linux-gnueabihf --prefix=/usr \
    --enable-opengles --enable-opengles3 --enable-opengles3_1 --enable-opengles3_2 --enable-egl \
    --enable-mali_fbdev --enable-alsa --enable-udev --enable-zlib --enable-neon --enable-floathard --enable-threads \
    --disable-sdl --disable-sdl2 --disable-opengl --disable-opengl_core --disable-vulkan --disable-x11 \
    --disable-wayland --disable-kms --disable-pulse --disable-jack --disable-oss --disable-ffmpeg --disable-qt \
    --disable-dbus --disable-ssl --disable-systemd --disable-freetype --disable-libusb --disable-hid --disable-bluetooth \
    --disable-networking --disable-online_updater --disable-discord --disable-cheevos --disable-mcp \
    --disable-microphone --disable-langextra --disable-rewind --disable-runahead --disable-bsv_movie \
    --disable-modeline --disable-cdrom --disable-parport --disable-blissbox --disable-translate
for feature in MALI_FBDEV MENU OPENGLES3 EGL NEON UDEV ALSA DYNAMIC ZLIB THREADS;do
    grep -q "^#define HAVE_${feature} 1" config.h || { echo "Missing $feature" >&2;exit 1; }
done
# The vendor Mali DSO references versioned libstdc++ symbols. The board
# runtime exports them unversioned. Check every binding with that loader.
make -j"${JOBS:-4}" GIT_VERSION=d9b9d6e EGL_LIBS="-L$s/lib -lEGL -Wl,--allow-shlib-undefined,--no-as-needed -lmali -lstdc++"
arm-linux-gnueabihf-strip -o retroarch-lite retroarch
"$QEMU_ARM" -L "$LIBROOT" -E "LD_LIBRARY_PATH=$LIBROOT/lib:$LIBROOT/usr/lib" \
    -E LD_BIND_NOW=1 ./retroarch-lite --version
