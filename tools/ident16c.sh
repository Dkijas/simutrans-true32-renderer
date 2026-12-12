#!/bin/bash
# ident16c.sh - is the one-digit status-bar difference on tflat (x 146..151, y 787..794; x3rb shows 4, old/base show 3)
# run-to-run variation rather than rendering? Re-run x3rb-X16-s3, old-X16-s3 and s2t-sdl3 on tflat three times each
# (out/i16r-<exe>-tflat-<n>) and report, per run, the status-bar digit region hash and whether the rest of each frame equals
# the first ident16 run of old-X16-s3. Then a full comparison with the status bar row band y 784..799 masked, all saves.
set -u
L=$LAB/_stlab-xr32-feedback-01; D=$L/work/run-i16; G=/c/msys64/mingw64/bin/gdb.exe; PY=/c/msys64/mingw64/bin/python.exe
plan() {
  local p="frames:1;pause:x;$1frames:30"
  for z in 7 0 10 13; do p="$p;zoomto:$z;darkness:0;frames:30;dump16:z$z-l0a;frames:10;dump16:z$z-l0b;darkness:4;frames:30;dump16:z$z-l4a;frames:10;dump16:z$z-l4b"; done
  echo "$p"
}
{
  echo "== ident16c $(date -Is): repeat runs on tflat"
  for n in 1 2 3; do for e in x3rb-X16-s3 old-X16-s3 s2t-sdl3; do
    O=$L/out/i16r-$e-tflat-$n; rm -rf "${O:?}"; mkdir -p $O
    cp -f $L/build/$e/simutrans/simutrans.exe $D/i16-$e.exe
    ( cd $D && env -u SIMUTRANS_XR32 SDL_VIDEODRIVER=dummy GATE_OUT=$(cygpath -m $O) GATE_PLAN="$(plan "")" timeout 1200 $G -batch -x $(cygpath -m $L/tools/gdbgate.py) \
        --args ./i16-$e.exe -use_workdir -objects pak128.german-25c -load tflat -nosound -nomidi -singleuser -lang en -screensize 1280x800 > $O/gdb.log 2>&1 )
    echo "  run $e tflat #$n: rc=$? frames $(ls $O | grep -c fb16_)"
  done; done
  $PY -I $L/tools/ident16_mask.py $L/out
  echo "IDENT16C_DONE $(date -Is)"
} >> $L/logs/ident16.txt 2>&1
