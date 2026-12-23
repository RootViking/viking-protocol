#!/usr/bin/env bash
# Builds dist/ (WebAssembly). Needs the Emscripten SDK on PATH and LIBS pointing at a folder with
# jolt/ ozz/ effekseer/ checkouts plus their compiled archives (see README).
set -e; cd "$(dirname "$0")"; mkdir -p dist; L="${LIBS:?set LIBS}"; mkdir -p "$L/obj"
CX="-O3 -ffast-math -fno-finite-math-only -msimd128 -msse4.2 -std=c++20 -fno-rtti"
JD="-DNDEBUG -DJPH_OBJECT_LAYER_BITS=16 -DJPH_USE_CPU_COMPUTE -DJPH_USE_WGPU"
em++ $CX $JD -Wall -Wno-unused-variable -Wno-missing-braces -Wno-unused-function -Wno-unused-but-set-variable -Wno-misleading-indentation -Wno-dangling-else -Wno-unused-value -I"$L/jolt" -I"$L/ozz/include" -I"$L/effekseer/Dev/Cpp/Effekseer" -I"$L/effekseer/Dev/Cpp/EffekseerRendererGL" -I"$L/effekseer/Dev/Cpp/EffekseerRendererCommon" -I"$L/effekseer/Dev/Cpp" -c src/game.cpp -o "$L/obj/game.o"
em++ -O3 "$L/obj/game.o" "$L/bj/libJolt.a" "$L/out/libozz.a" "$L/be/Dev/Cpp/EffekseerRendererGL/libEffekseerRendererGL.a" "$L/be/Dev/Cpp/EffekseerRendererCommon/libEffekseerRendererCommon.a" "$L/be/Dev/Cpp/Effekseer/libEffekseer.a" -o dist/game.js \
  -sMIN_WEBGL_VERSION=2 -sMAX_WEBGL_VERSION=2 -sFULL_ES3=1 -sSINGLE_FILE=1 -sINITIAL_MEMORY=256MB -sSTACK_SIZE=1MB -sENVIRONMENT=web -sEXPORTED_RUNTIME_METHODS=HEAPF32 \
  --embed-file assets/hero.bin@/hero.bin $([ -f assets/herobody.bin ] && echo --embed-file assets/herobody.bin@/herobody.bin) --embed-file assets/statue.bin@/statue.bin --embed-file assets/prow.bin@/prow.bin $(for f in weapons ship tree boughs treerune ring ringrune hammer hammerrune statue_lo prow_lo ship_lo tree_lo boughs_lo treerune_lo ring_lo ringrune_lo hammer_lo hammerrune_lo; do echo --embed-file assets/$f.bin@/$f.bin; done) $(for a in 0 1 2 3; do [ -f assets/lm$a.bin ] && echo --embed-file assets/lm$a.bin@/lm$a.bin; done) $([ -f assets/warden.bin ] && echo --embed-file assets/warden.bin@/warden.bin) --embed-file assets/anim@/anim --embed-file assets/fx@/fx "$@"
cp web/index.html web/audio.js dist/
python3 -I - web/tex dist/tex.js <<'PY'
import base64,sys
open(sys.argv[2],'w').write('globalThis.VP_TEX=['+','.join('"'+base64.b64encode(open(f'{sys.argv[1]}/{n}.jpg','rb').read()).decode()+'"' for n in('stone','floor','wood','metal'))+'];')
import os
sk=[f'{d}/{c}_{k}.jpg' for d,c in((sys.argv[1],'warden'),('assets','hero')) for k in('col','nrm')]
open(sys.argv[2],'a').write('globalThis.VP_SKIN=['+','.join('"'+base64.b64encode(open(p,'rb').read()).decode()+'"' for p in sk if os.path.exists(p))+'];')
PY
if [ -d web/music ]; then mkdir -p dist/music; cp web/music/*.mp3 dist/music/; fi
