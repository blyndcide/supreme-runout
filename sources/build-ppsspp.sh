#!/usr/bin/env bash
# Run beside a patched PPSSPP v1.17.1 checkout named ppsspp (see BUILD.md).
set -euo pipefail
: "${BOARD_SYSROOT:?Set BOARD_SYSROOT to the cabinet development sysroot}"
prefix=${CROSS_COMPILE:-arm-linux-gnueabihf-}
cc=$(command -v "${prefix}gcc")
cxx=$(command -v "${prefix}g++")
src=$(realpath ppsspp)
out=$(realpath -m build-ppsspp)
if [[ $(git -C "$src" rev-parse HEAD) != d479b74ed9c3e321bc3735da29bc125a2ac3b9b2 ]] ||
   ! grep -q 'ULUS10025.glshadercache' "$src/GPU/GLES/GPU_GLES.cpp"; then
    echo "Apply patches/ppsspp-1.17.1.patch to PPSSPP v1.17.1 first." >&2
    exit 1
fi
flags="-mcpu=cortex-a53 -mfpu=neon-vfpv4 -mfloat-abi=hard -I$BOARD_SYSROOT/usr/include"
flags+=" -ffile-prefix-map=$src=. -ffile-prefix-map=$out=build -ffile-prefix-map=$BOARD_SYSROOT=sysroot"
link="-L$BOARD_SYSROOT/usr/lib -Wl,-rpath-link,$BOARD_SYSROOT/usr/lib -static-libstdc++ -static-libgcc"
cmake -G Ninja -S "$src" -B "$out" \
    -DCMAKE_SYSTEM_NAME=Linux -DCMAKE_SYSTEM_PROCESSOR=arm \
    -DCMAKE_C_COMPILER="$cc" -DCMAKE_CXX_COMPILER="$cxx" -DCMAKE_ASM_COMPILER="$cc" \
    -DCMAKE_FIND_ROOT_PATH="$BOARD_SYSROOT;$("$cc" -print-sysroot)" \
    -DCMAKE_FIND_ROOT_PATH_MODE_PROGRAM=NEVER -DCMAKE_FIND_ROOT_PATH_MODE_LIBRARY=ONLY \
    -DCMAKE_FIND_ROOT_PATH_MODE_INCLUDE=ONLY -DCMAKE_FIND_ROOT_PATH_MODE_PACKAGE=ONLY \
    -DCMAKE_C_FLAGS="$flags" -DCMAKE_CXX_FLAGS="$flags" -DCMAKE_SKIP_RPATH=ON \
    -DCMAKE_SHARED_LINKER_FLAGS="$link" -DCMAKE_MODULE_LINKER_FLAGS="$link" \
    -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DCMAKE_BUILD_TYPE=Release \
    -DLIBRETRO=ON -DARM=ON -DARMV7=ON -DUSING_GLES2=ON -DUSING_EGL=ON -DUSING_FBDEV=ON \
    -DUSING_X11_VULKAN=OFF -DUSE_WAYLAND_WSI=OFF -DUSE_DISCORD=OFF \
    -DUSE_SYSTEM_LIBPNG=OFF -DUSE_SYSTEM_FFMPEG=OFF
cmake --build "$out" --target ppsspp_libretro --parallel "${JOBS:-4}"
"${prefix}strip" --strip-unneeded -o ppsspp_libretro.so "$out/lib/ppsspp_libretro.so"
