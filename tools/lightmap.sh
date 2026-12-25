#!/bin/sh
# Bakes arena lighting into assets/lm0.bin. Run after any change to src/level.h
set -e; cd "$(dirname "$0")/.."; L=${LIBS:?set LIBS}; mkdir -p "$L/lmb"
JD=$(grep -m1 '^JD=' build.sh | cut -d'"' -f2)
em++ -O3 -ffast-math -fno-finite-math-only -msimd128 -msse4.2 -std=c++20 -fno-rtti $JD -w -I"$L/jolt" -I"$L/ozz/include" tools/lightmap.cpp "$L/bj/libJolt.a" "$L/out/libozz.a" -sENVIRONMENT=node -sNODERAWFS -sINITIAL_MEMORY=512MB -sSTACK_SIZE=1MB -o "$L/lmb/lightmap.js"
N=${JOBS:-4}; for p in $(seq 0 $((N - 1))); do node "$L/lmb/lightmap.js" 0 ${RAYS:-64} "$L/lmb/part$p" $p $N & done; wait
python3 - "$L/lmb" $N assets/lm0.bin <<'PY'
import sys
d,n,o=sys.argv[1],int(sys.argv[2]),sys.argv[3];b=[open(f'{d}/part{p}','rb').read() for p in range(n)];a=int.from_bytes
r=0;pos=0;out=b''
for k in range(2): # two vertex lists: count, then colours. Every part holds zeros where it did no work
    c=b[0][pos:pos+4];m=a(c,'little')*2;v=0
    for x in b:v|=a(x[pos+4:pos+4+m],'little')
    out+=c+v.to_bytes(m,'little');pos+=4+m
v=0
for x in b:v|=a(x[pos:],'little')
out+=v.to_bytes(len(b[0])-pos,'little');open(o,'wb').write(out);print(len(out),'bytes')
PY
