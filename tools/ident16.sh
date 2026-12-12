#!/bin/bash
# ident16.sh - feedback-01 copy of _stlab-xr32-arch-01/tools/ident16.sh (same plans, same saves, same gdbgate method; this lane's
# gdbgate.py). Run folder work/run-i16: base files of work/run, junctions (read only) to the pak64.german-scn and pak128.german-25c
# that arch-01's junctions point at, copies of its saves px40scene / tpyr / tflat. Missing pak: STOP (fail closed).
#   zoom 1/1, 2/1, 1/2, 1/8 at darkness 0 and 4; world paused on the first frame; two dumps 10 frames apart (stable = equal)
#   pairs: s2t-sdl3 vs base-sdl3, s2t-sdl2 vs base-sdl2 (stage 2 on r12425); x3rb-X16-s3 vs old-X16-s3 (XR32 16-bit, C vs D)
#   CONTROL A/A: base-sdl3 against a second copy of its own bytes (base-sdl3b) must be identical; SENSITIVITY: x3rb-X16-s3 vs
#   base-sdl3 must DIFFER on the zoomed-out frames (XR32's outside-map repaint), as it did in arch-01
set -u
L=$LAB/_stlab-xr32-feedback-01; D=$L/work/run-i16; G=/c/msys64/mingw64/bin/gdb.exe; A=$LAB/_stlab-xr32-arch-01/work/run
if [ ! -f $D/.ready ]; then
  mkdir -p $D/save; for f in $L/work/run/*; do b=$(basename $f); case $b in save|pak|settings.xml|*.log|screenshot) ;; *) cp -r $f $D/ ;; esac; done
  # paks: junctions created beforehand (PowerShell New-Item -ItemType Junction) to the lanes arch-01's own junctions point at
  for s in px40scene tpyr tflat; do cp $A/save/$s.sve $D/save/; done; touch $D/.ready
fi
for p in pak64.german-scn pak128.german-25c; do [ -f $D/$p/ground.Outside.pak ] || ls $D/$p/*.pak > /dev/null 2>&1 || { echo "pak $p missing in $D: STOP" >> $L/logs/ident16.txt; exit 1; }; done
mkdir -p $L/build/base-sdl3b/simutrans; cp -f $L/build/base-sdl3/simutrans/simutrans.exe $L/build/base-sdl3b/simutrans/simutrans.exe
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
cmpset() { # cand ref save
  local n=0 same=0 diff=""
  for f in $L/out/i16-$2-$3/fb16_*.raw; do b=$(basename $f); n=$((n+1)); if cmp -s $f $L/out/i16-$1-$3/$b; then same=$((same+1)); else diff="$diff ${b#fb16_}"; fi; done
  echo "  COMPARE $1 vs $2 on $3: $same of $n frames identical${diff:+; differ:$diff}"
}
EX="base-sdl3 base-sdl3b s2t-sdl3 base-sdl2 s2t-sdl2 old-X16-s3 x3rb-X16-s3"
{
  echo "== ident16 $(date -Is) gdbgate $(sha256sum < $L/tools/gdbgate.py | cut -c1-16)"
  for t in "px40scene pak64.german-scn lookat:10,10;" "tpyr pak128.german-25c -" "tflat pak128.german-25c -"; do set -- $t
    X=""; [ "$3" != "-" ] && X="$3"
    P=$(plan "$X")
    for e in $EX; do run $e $1 $2 "$P"; done
    for e in $EX; do stable $e $1; done
    cmpset base-sdl3b base-sdl3 $1; cmpset s2t-sdl3 base-sdl3 $1; cmpset s2t-sdl2 base-sdl2 $1; cmpset x3rb-X16-s3 old-X16-s3 $1; cmpset x3rb-X16-s3 base-sdl3 $1
  done
  echo "IDENT16_DONE $(date -Is)"
} >> $L/logs/ident16.txt 2>&1
