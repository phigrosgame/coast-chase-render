#!/bin/bash
# builds Intel Open Image Denoise 2.3.3 from source on 64-bit ARM Linux and puts it into lib-arm64. Needs g++, cmake, curl, python3
set -e
R=$(cd "$(dirname "$0")/.." && pwd); W=$R/work/oidn-arm64; mkdir -p $W; cd $W
get() { [ -s "$2" ] || curl -fSL --retry 3 -o "$2" "$1"; }
get https://github.com/RenderKit/oidn/releases/download/v2.3.3/oidn-2.3.3.src.tar.gz oidn.tgz
get https://github.com/ispc/ispc/releases/download/v1.26.0/ispc-v1.26.0-linux.aarch64.tar.gz ispc.tgz
[ -d oidn-2.3.3 ] || tar xf oidn.tgz; ls -d ispc-*/ >/dev/null 2>&1 || tar xf ispc.tgz
ISPC=$(find $W -type f -name ispc -path '*bin*' | head -1); $ISPC --version
if [ -f /usr/include/oneapi/tbb/version.h ]; then TBB=/usr; else
  [ -d oneTBB ] || git clone -q --depth 1 -b v2021.13.0 https://github.com/uxlfoundation/oneTBB
  cmake -S oneTBB -B tbb-build -DCMAKE_BUILD_TYPE=Release -DTBB_TEST=OFF -DTBB_STRICT=OFF -DCMAKE_INSTALL_PREFIX=$W/tbb >/dev/null; cmake --build tbb-build -j$(nproc) --target install >/dev/null; TBB=$W/tbb; fi
cmake -S oidn-2.3.3 -B build -DCMAKE_BUILD_TYPE=Release -DISPC_EXECUTABLE=$ISPC -DTBB_ROOT=$TBB -DOIDN_APPS=OFF -DOIDN_INSTALL_DEPENDENCIES=ON -DCMAKE_INSTALL_PREFIX=$W/install
cmake --build build -j$(nproc) --target install
L=$(dirname $(find $W/install -name "libOpenImageDenoise.so.2" | head -1)); cp -L $L/libOpenImageDenoise.so.2 $R/lib-arm64/; cp $L/libOpenImageDenoise_core.so.2.3.3 $L/libOpenImageDenoise_device_cpu.so.2.3.3 $R/lib-arm64/; ls -la $R/lib-arm64; echo "OIDN ARM64 DONE"
