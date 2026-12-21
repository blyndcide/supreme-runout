#!/usr/bin/env bash
# Run in a scratch directory containing the extracted source tree.
set -eu
here=$(cd -- "$(dirname -- "$0")" && pwd)
t=${CROSS_COMPILE:-arm-linux-gnueabihf-}
opts=(-j"${JOBS:-4}" platform=rpi3 CC="${t}gcc" CXX="${t}g++" AR="${t}ar")
case "${1:-}" in
  fbneo)
    dir=fbneo/src/burner/libretro
    make -C "$dir" "${opts[@]}" USE_CYCLONE=0 GIT_VERSION=e1be567 GIT_DATE=261214 \
      LD="${t}g++ -static-libgcc -static-libstdc++"
    ;;
  mame2003)
    dir=mame2003
    make -C "$dir" "${opts[@]}" GIT_VERSION=6db8b53 LD="${t}gcc"
    ;;
  flycast)
    FLYCAST_SRC="$PWD/flycast" bash "$here/../build-flycast.sh" 'GIT_VERSION=" 8e4fa54"'
    exit 0
    ;;
  mupen64plus_next)
    dir=mupen64plus_next
    s=${BOARD_SYSROOT:?Set BOARD_SYSROOT}/usr
    make -C "$dir" -j"${JOBS:-4}" platform=armv8-cortexa53-neon-vfpv4-hardfloat ARCH=arm FORCE_GLES3=1 \
      CC="${t}gcc -I$s/include" CXX="${t}g++ -I$s/include -static-libstdc++ -static-libgcc -L$s/lib -Wl,-z,noexecstack" \
      AR="${t}ar" GL_LIB="-lGLESv2 -lmali" 'GIT_VERSION=" 8623e49"'
    ;;
  *) echo "Usage: $0 fbneo|mame2003|flycast|mupen64plus_next" >&2; exit 2 ;;
esac
"${t}strip" -o "${1}_libretro.so" "$dir/${1}_libretro.so"
