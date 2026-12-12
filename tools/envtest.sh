#!/bin/bash
# envtest.sh - LAB ONLY. R2 (makeobj environment variables) and R1 (renames change no output), measured on pak bytes.
# Fixture: a generated 64x64 PNG (opaque, translucent, player-colour and transparent pixels) + a one-tile building .dat.
#   A   x3r makeobj, MAKEOBJ_XR32_WRITE=1                         -> XR32 nodes
#   A2  the same again                                            -> A/A: identical to A (no timestamps)
#   B   x3r makeobj, STLAB_XR32_WRITE=1 (deprecated name)         -> identical to A, plus a deprecation warning
#   C   x3r makeobj, no variable                                  -> no XR32 nodes: must DIFFER from A (control)
#   D   x3r makeobj, MAKEOBJ_XR32_WRITE=0 and STLAB_XR32_WRITE=1  -> the new name wins: identical to C
#   E   x3  makeobj (before the renames), STLAB_XR32_WRITE=1      -> identical to A (renames change no output)
#   F   x3r, MAKEOBJ_XR32_WRITE=1 MAKEOBJ_XR32_DEFLATE=0           -> differs from A (uncompressed base plane)
#   G   x3r, MAKEOBJ_XR32_WRITE=1 STLAB_XR32_DEFLATE=0             -> identical to F
#   H   x3  (before), STLAB_XR32_WRITE=1 STLAB_XR32_DEFLATE=0      -> identical to F
set -u
L=$LAB/_stlab-xr32-feedback-01; W=$L/work/envtest; PY="/c/msys64/mingw64/bin/python.exe -I"
rm -rf "${W:?}"; mkdir -p $W/src $W/out
$PY - "$(cygpath -m $W/src)" <<'PY'
import struct, sys, zlib
d = sys.argv[1]
w = h = 64
px = bytearray()
for y in range(h):
    px.append(0)
    for x in range(w):
        if x < 8 or y < 8:
            r, g, b, a = 0xE7, 0xFF, 0xFF, 255            # transparent key
        elif x < 24:
            r, g, b, a = 0x24, 0x4B, 0x67, 255            # player colour 1 (special)
        elif x < 40:
            r, g, b, a = (x * 5) & 255, (y * 3) & 255, 90, 255
        else:
            r, g, b, a = 200, (x * y) & 255, 40, 64 + (y & 127)   # translucent
        px += bytes((r, g, b, a))
def ch(t, b):
    return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b) & 0xFFFFFFFF)
open(d + "/envtest.png", "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + ch(b"IDAT", zlib.compress(bytes(px), 9)) + ch(b"IEND", b""))
open(d + "/envtest.dat", "w", newline="\n").write("obj=building\nname=LabXR32EnvTest\ntype=cur\ndims=1,1,1\nBackImage[0][0][0][0][0][0]=envtest.0.0\n")
PY
run() { # label exe env...
  local lab=$1 exe=$2; shift 2
  ( cd $W/src && env -u MAKEOBJ_XR32_WRITE -u STLAB_XR32_WRITE -u MAKEOBJ_XR32_DEFLATE -u STLAB_XR32_DEFLATE -u MAKEOBJ_XR32_SEMANTIC_REPORT \
      -u STLAB_SEM_REPORT -u MAKEOBJ_XR32_NIGHT_UNMIX -u STLAB_NIGHT_UNMIX "$@" $exe pak64 ../out/$lab.pak envtest.dat > ../out/$lab.log 2>&1 )
  echo "  $lab rc=$? $* size $(stat -c %s $W/out/$lab.pak 2>/dev/null || echo 0) sha256 $(sha256sum < $W/out/$lab.pak | cut -c1-16) deprecation-warnings $(grep -c 'deprecated' $W/out/$lab.log)"
}
same() { cmp -s $W/out/$1.pak $W/out/$2.pak && echo "  $1 == $2: IDENTICAL" || echo "  $1 == $2: DIFFERENT"; }
X3R=$L/build/x3rb-makeobj/src/makeobj/makeobj.exe; X3=$L/build/x3b-makeobj/src/makeobj/makeobj.exe
{
  echo "== envtest $(date -Is) x3r makeobj $(sha256sum < $X3R | cut -c1-16) x3 makeobj $(sha256sum < $X3 | cut -c1-16) png $(sha256sum < $W/src/envtest.png | cut -c1-16)"
  run A  $X3R MAKEOBJ_XR32_WRITE=1
  run A2 $X3R MAKEOBJ_XR32_WRITE=1
  run B  $X3R STLAB_XR32_WRITE=1
  run C  $X3R
  run D  $X3R MAKEOBJ_XR32_WRITE=0 STLAB_XR32_WRITE=1
  run E  $X3  STLAB_XR32_WRITE=1
  run F  $X3R MAKEOBJ_XR32_WRITE=1 MAKEOBJ_XR32_DEFLATE=0
  run G  $X3R MAKEOBJ_XR32_WRITE=1 STLAB_XR32_DEFLATE=0
  run H  $X3  STLAB_XR32_WRITE=1 STLAB_XR32_DEFLATE=0
  echo "-- expected IDENTICAL"; same A A2; same A B; same C D; same A E; same F G; same F H
  echo "-- expected DIFFERENT (controls)"; same A C; same A F
  echo "-- B's warning: $(grep -m1 deprecated $W/out/B.log)"
  echo "ENVTEST_DONE"
} 2>&1 | tee -a $L/logs/envtest.txt
