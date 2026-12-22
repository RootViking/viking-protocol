#!/usr/bin/env bash
# Fetches and compiles Jolt, ozz-animation and Effekseer for the web into $LIBS. Needs the Emscripten SDK, cmake and ninja.
set -e; T="$(cd "$(dirname "$0")" && pwd)"; mkdir -p "${LIBS:?set LIBS}"/{out,bo}; cd "$LIBS"
[ -d jolt ] || git clone --depth 1 https://github.com/jrouwe/JoltPhysics jolt
[ -d ozz ] || git clone --depth 1 https://github.com/guillaumeblanc/ozz-animation ozz
[ -d effekseer ] || { git clone --depth 1 https://github.com/effekseer/Effekseer effekseer; git -C effekseer apply "$T/effekseer-webgl.patch"; }
emcmake cmake -S jolt/Build -B bj -G Ninja -DCMAKE_BUILD_TYPE=Distribution -DTARGET_UNIT_TESTS=OFF -DTARGET_HELLO_WORLD=OFF -DTARGET_PERFORMANCE_TEST=OFF -DTARGET_SAMPLES=OFF -DTARGET_VIEWER=OFF -DUSE_WASM_SIMD=ON -DENABLE_OBJECT_STREAM=OFF -DINTERPROCEDURAL_OPTIMIZATION=OFF
ninja -C bj Jolt
emcmake cmake -S effekseer -B be -G Ninja -DCMAKE_BUILD_TYPE=Release -DBUILD_EXAMPLES=OFF -DBUILD_TOOLS=OFF -DBUILD_TEST=OFF -DNETWORK_ENABLED=OFF -DUSE_OPENGLES3=ON -DUSE_OPENAL=OFF -DBUILD_VULKAN=OFF -DCMAKE_CXX_FLAGS="-include cstdlib -include cstring -msimd128"
ninja -C be
cd ozz; find src/base src/animation/runtime src/animation/offline -name "*.cc" | grep -v -E "tools|gltf|fbx" | xargs -P4 -I{} sh -c 'em++ -c -O3 -msimd128 -msse2 -std=c++17 -Iinclude -Isrc {} -o ../bo/$(echo {}|tr / _).o'
emar rcs ../out/libozz.a ../bo/*.o
