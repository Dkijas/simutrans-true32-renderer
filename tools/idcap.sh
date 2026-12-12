#!/bin/bash
# feedback-01 copy of _stlab-xr32-arch-01/tools/idcap.sh: lane paths, run folder work/run-tcc, tools/gdbgate.py of this lane (reads
# xr32_slots or stlab_slots and records which in state.json "slot_symbols").
# idcap.sh <exe ...> - XR32 identity captures, copied from _stlab-xr32-testing8-graphics-zoom-01/tools/a10_ident.sh (same plans, same
# saves, same gdbgate.py of the testing-8 gate), so that testing-9 can be compared row by row with testing-8's release executable
# (t8c-s3 = 6f323264, captures in that lab's out/id-t8c-s3-*, read only):
#   T-N / T-NK  every generated climate / snow tile (terraindraw, A12) of terrainA12scene, PAK128.German 2.5 N and NK, 5 zooms
#   W           every coast water tile (waterdraw, A4, stages 0 and 7) of coastworld, 5 zooms
#   DN          every XR32 image drawn alone at 3/4 with day/night ON at light level 4
# Run folder work/run/tcc (prepared exactly as tools/gate/tcc_runs.sh prepares it). Output out/id-<exe>-*/, one line per run.
set -u
L=$LAB/_stlab-xr32-feedback-01
A=$LAB/_stlab-xr32-a12-p1-cache-01/work/run
TCC=$LAB/_stlab-xr32-tcc-consolidation-01/run/gxon-zFX3
G=/c/msys64/mingw64/bin/gdb.exe
R=$L/work/run-tcc
if [ ! -f $R/.ready ]; then
  mkdir -p $R/save
  for f in $A/win-TCC/*; do b=$(basename "$f"); case "$b" in settings.xml|*.log|autosave*|screenshot|pak*|save|*.exe|squirrel_types_scenario.awk) ;; *) cp -a "$f" "$R/$b" ;; esac; done
  cp -al $TCC/pak192.comic $R/pak192.comic
  cp -al $A/win/pak128.german-25c $R/pak128.german-25c
  touch $R/.ready
fi
for s in terrainA12scene coastworld; do [ -f $R/save/$s.sve ] || cp $A/win/save/$s.sve $R/save/; done
[ -d $R/pak128.german-25c-NK ] || cp -al $A/win/pak128.german-25c-NK $R/pak128.german-25c-NK
run() { # exe label pak save plan [night]
  local E=$1 O=$L/out/id-$1-$2; rm -rf "${O:?}"; mkdir -p $O
  { echo "exe=$E sha256=$(sha256sum < $R/$E.exe | cut -c1-64)"; echo "pak=$3 save=$4"; echo "plan=$5"; echo "night=${6:-}"; echo "start=$(date -Is)"; } > $O/run.txt
  local LOAD=""; [ "$4" != - ] && LOAD="-load $4"
  ( cd $R && env -u SIMUTRANS_XR32 SIMUTRANS_XR32=1 SDL_VIDEODRIVER=dummy GATE_OUT=$(cygpath -m $O) GATE_PLAN="$5" GATE_DRAWALL_NIGHT=${6:-} \
      GATE_IDS= GATE_NIGHT_IDS= GATE_HASHONLY=1 GATE_AREA=320 GATE_WSTAGES=0,7 timeout 5400 $G -batch -x $(cygpath -m $L/tools/gdbgate.py) \
      --args ./$E.exe -use_workdir -objects $3/ $LOAD -nosound -nomidi -singleuser -lang en -screensize 1920x1080 > $O/gdb.log 2>&1 )
  echo "rc=$? end=$(date -Is)" >> $O/run.txt
  echo "id-$E-$2 $(grep -o 'rc=[0-9]*' $O/run.txt) files $(ls $O | grep -c csv) errors $(grep -o '"errors": \[[^]]*\]' $O/state.json 2>/dev/null)"
}
PRE="frames:20;call:closeall;xr32:x;dayforce:x;frames:4"
seqz() { local k=$1 o=""; for z in 7 0 6 8 10; do o="$o;zoomto:$z;$k:z$z"; done; echo "${o#;}"; }
for E in "$@"; do
  cp -f $L/build/$E/simutrans/simutrans.exe $R/$E.exe
  run $E T-N pak128.german-25c terrainA12scene "$PRE;$(seqz terraindraw)"
  run $E T-NK pak128.german-25c-NK terrainA12scene "$PRE;$(seqz terraindraw)"
  run $E W pak128.german-25c coastworld "$PRE;$(seqz waterdraw)"
  run $E DN pak128.german-25c - "frames:40;call:closeall;frames:4;zoomto:8;drawall:n4z8" 4
done
