#!/bin/bash
# ident16b.sh - supplement to ident16.sh. "x3rb-X16-s3 vs old-X16-s3" mixes two changes: the XR32 tree (C vs D) and the trunk
# r12423 -> r12425 (U2/U3 change ground words on pak64.german, see dumpdiff-standard). Separate them, frame by frame:
#   C16 vs B   : x3rb-X16-s3 vs s2t-sdl3     (XR32 at 16 bit against its own base)
#   D16 vs A0  : old-X16-s3  vs r12423-sdl3  (the published XR32 at 16 bit against its own base, r12423)
#   A0 vs A    : r12423-sdl3 vs base-sdl3    (the upstream change alone)
# Expected: the same frames differ in C16-vs-B as in D16-vs-A0 (zoomed-out outside-map repaint);
# every frame where C16 and D16 differ also differs between A0 and A.
# r12423-sdl3 = a copy of _stlab-xr32-arch-01/build/base-s3 (ref c547e90, r12423, sha256 ec360704..., read only).
set -u
L=$LAB/_stlab-xr32-feedback-01; D=$L/work/run-i16; G=/c/msys64/mingw64/bin/gdb.exe
SRC=$LAB/_stlab-xr32-arch-01/build/base-s3/simutrans/simutrans.exe
mkdir -p $L/build/r12423-sdl3/simutrans && cp -f $SRC $L/build/r12423-sdl3/simutrans/simutrans.exe || { echo "copy failed: STOP" >> $L/logs/ident16.txt; exit 1; }
[ "$(sha256sum < $L/build/r12423-sdl3/simutrans/simutrans.exe | cut -c1-16)" = ec360704426b1e20 ] || { echo "r12423 exe hash mismatch: STOP" >> $L/logs/ident16.txt; exit 1; }
for p in pak64.german-scn pak128.german-25c; do ls $D/$p/*.pak > /dev/null 2>&1 || { echo "pak $p missing: STOP" >> $L/logs/ident16.txt; exit 1; }; done
plan() {
  local p="frames:1;pause:x;$1frames:30"
  for z in 7 0 10 13; do p="$p;zoomto:$z;darkness:0;frames:30;dump16:z$z-l0a;frames:10;dump16:z$z-l0b;darkness:4;frames:30;dump16:z$z-l4a;frames:10;dump16:z$z-l4b"; done
  echo "$p"
}
run() { # exe save pak plan
  local O=$L/out/i16-$1-$2; rm -rf "${O:?}"; mkdir -p $O
  cp -f $L/build/$1/simutrans/simutrans.exe $D/i16-$1.exe
  { echo "exe=$1 sha256=$(sha256sum < $D/i16-$1.exe | cut -c1-64)"; echo "save=$2 sha256=$(sha256sum < $D/save/$2.sve | cut -c1-64) pak=$3"; echo "plan=$4"; } > $O/run.txt
  ( cd $D && env -u SIMUTRANS_XR32 SDL_VIDEODRIVER=dummy GATE_OUT=$(cygpath -m $O) GATE_PLAN="$4" timeout 1200 $G -batch -x $(cygpath -m $L/tools/gdbgate.py) \
      --args ./i16-$1.exe -use_workdir -objects $3 -load $2 -nosound -nomidi -singleuser -lang en -screensize 1280x800 > $O/gdb.log 2>&1 )
  echo "rc=$?" >> $O/run.txt
  echo "  run $1 $2: $(tail -1 $O/run.txt) frames $(ls $O | grep -c fb16_) errors $(grep -o '"errors": \[[^]]*\]' $O/state.json 2>/dev/null)"
}
stable() { local n=0 s=0; for f in $L/out/i16-$1-$2/fb16_*a.raw; do n=$((n+1)); cmp -s $f ${f%a.raw}b.raw && s=$((s+1)); done; echo "  STABLE $1 on $2: $s of $n"; }
dset() { # a b save -> list of differing frame names
  for f in $L/out/i16-$2-$3/fb16_*.raw; do b=$(basename $f); cmp -s $f $L/out/i16-$1-$3/$b || echo ${b#fb16_}; done | tr '\n' ' '
}
cmpset() { local d n; d=$(dset $1 $2 $3); n=$(ls $L/out/i16-$2-$3/fb16_*.raw | wc -l); echo "  COMPARE $1 vs $2 on $3: $((n - $(echo $d | wc -w))) of $n frames identical${d:+; differ: $d}"; }
{
  echo "== ident16b $(date -Is): separating the XR32 change from the upstream r12423 -> r12425 change"
  for t in "px40scene pak64.german-scn lookat:10,10;" "tpyr pak128.german-25c -" "tflat pak128.german-25c -"; do set -- $t
    X=""; [ "$3" != "-" ] && X="$3"
    run r12423-sdl3 $1 $2 "$(plan "$X")"; stable r12423-sdl3 $1
    for e in base-sdl3 s2t-sdl3 old-X16-s3 x3rb-X16-s3; do [ -f $L/out/i16-$e-$1/fb16_z7-l0a.raw ] || echo "  MISSING frames of $e on $1: STOP"; done
    cmpset x3rb-X16-s3 s2t-sdl3 $1; cmpset old-X16-s3 r12423-sdl3 $1; cmpset r12423-sdl3 base-sdl3 $1
    c=$(dset x3rb-X16-s3 s2t-sdl3 $1); d=$(dset old-X16-s3 r12423-sdl3 $1)
    [ "$c" = "$d" ] && echo "  SAME FRAME SET: XR32 differs from its base on the same frames before and after the rebase" || echo "  FRAME SETS DIFFER: C16-vs-B [$c] D16-vs-A0 [$d]"
    u=$(dset r12423-sdl3 base-sdl3 $1); x=$(dset x3rb-X16-s3 old-X16-s3 $1); bad=""
    for f in $x; do case " $u " in *" $f "*) ;; *) bad="$bad $f";; esac; done
    echo "  C16-vs-D16 frames not explained by the upstream change: ${bad:-none}"
  done
  echo "IDENT16B_DONE $(date -Is)"
} >> $L/logs/ident16.txt 2>&1
