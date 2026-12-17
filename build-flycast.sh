#!/bin/bash
set -eu
cd "${FLYCAST_SRC:?Set FLYCAST_SRC to the patched source directory}"
t=${CROSS_COMPILE:-arm-linux-gnueabihf-}
: "${BOARD_SYSROOT:?Set BOARD_SYSROOT}"
flags="-marm -mcpu=cortex-a53 -mfpu=neon-fp-armv8 -mfloat-abi=hard -I$BOARD_SYSROOT/usr/include"
make -j"${JOBS:-4}" platform=rpi3mesa CC="${t}gcc $flags" CXX="${t}g++ $flags" AS="${t}gcc $flags" ASFLAGS="-DHOST_CPU=0x20000002 -D__LIBRETRO__ -c -fPIC -marm -mfloat-abi=hard" AR="${t}ar" STRIP="${t}strip" HAVE_OPENMP=0 HAVE_TEXUPSCALE=0 HAVE_VULKAN=0 HAVE_OIT=0 ENABLE_MODEM=0 GL_LIB="-L$BOARD_SYSROOT/usr/lib -lmali" LDFLAGS="-static-libstdc++ -static-libgcc -Wl,--no-undefined,-z,noexecstack" "$@"
${t}strip --strip-unneeded -o ../flycast_libretro.so flycast_libretro.so
