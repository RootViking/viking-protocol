#!/bin/sh
# Bakes arena lighting into assets/lm0..3.bin. Run after any change to src/level.h
set -e; cd "$(dirname "$0")/.."; L=${LIBS:?set LIBS}; mkdir -p "$L/lmb"
JD=$(grep -m1 '^JD=' build.sh | cut -d'"' -f2)
em++ -O3 -ffast-math -fno-finite-math-only -msimd128 -msse4.2 -std=c++20 -fno-rtti $JD -w -I"$L/jolt" -I"$L/ozz/include" tools/lightmap.cpp "$L/bj/libJolt.a" "$L/out/libozz.a" -sENVIRONMENT=node -sNODERAWFS -sINITIAL_MEMORY=512MB -sSTACK_SIZE=1MB -o "$L/lmb/lightmap.js"
for a in 0 1 2 3; do node "$L/lmb/lightmap.js" $a ${RAYS:-64} assets/lm$a.bin & done; wait
