#!/usr/bin/env bash
# Builds dist/game.js (WebAssembly embedded). Needs the Emscripten SDK on PATH.
set -e; cd "$(dirname "$0")"; mkdir -p dist
em++ -std=c++20 -O3 -ffast-math -Wall -Wno-unused-variable -Wno-missing-braces src/game.cpp -o dist/game.js \
  -sMIN_WEBGL_VERSION=2 -sMAX_WEBGL_VERSION=2 -sSINGLE_FILE=1 -sINITIAL_MEMORY=64MB -sALLOW_MEMORY_GROWTH=0 \
  -sENVIRONMENT=web -sEXPORTED_RUNTIME_METHODS=HEAPF32 "$@"
cp web/index.html web/audio.js dist/
if [ -d web/music ]; then mkdir -p dist/music; cp web/music/*.mp3 dist/music/; fi
