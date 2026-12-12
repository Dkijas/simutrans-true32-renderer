#!/bin/bash
# cfgtest.sh <C exe> <D exe> - feedback-01 copy of _stlab-xr32-arch-01/tools/cfgtest.sh (X2: xr32_images in simuconf.tab) on makie's
# PAK128.german 2.5 beta of 2026-12-01 (arch-01's extraction, zip bd8c8830..., read only; hard-link copy here, simuconf.tab unlinked
# before every write so the extraction is never written). Run folder work/run-cfg. Start-up world, SDL dummy, tools/gdbgate.py:
#   C1 <C>, pak xr32_images=1, no variable            -> on: night images found (then wieslet_check + its control)
#   C2 <C>, the same + SIMUTRANS_XR32=0                -> off
#   C3 <C>, no key anywhere                            -> off
#   C4 <C>, pak 1, user simuconf.tab xr32_images=0     -> off (user beats pak)
#   C5 <D>, pak 1, no variable                         -> on, same night images as C1 (the published candidate)
# The old C5 control (t9 without X2) does not apply: both candidates carry X2. The negative control of the night check is
# night plane := day plane on C1's dump, which must fail E4.
set -u
L=$LAB/_stlab-xr32-feedback-01; D=$L/work/run-cfg; G=/c/msys64/mingw64/bin/gdb.exe; PY="/c/msys64/mingw64/bin/python.exe -I"
SRC=$LAB/_stlab-xr32-arch-01/work/dl-beta-1201/x/simutrans/PAK128.german
ZIP=$LAB/_stlab-xr32-arch-01/work/dl-beta-1201/PAK128.german_2.5_beta.zip
CE=$1 DE=$2
if [ ! -f $D/.ready ]; then
  mkdir -p $D; for f in $L/work/run/*; do b=$(basename $f); case $b in save|pak|settings.xml|*.log|screenshot) ;; *) cp -r $f $D/ ;; esac; done
  cp -al $SRC $D/pak128.german-b1201; touch $D/.ready
fi
PK=$D/pak128.german-b1201; SC=$PK/config/simuconf.tab; ORIG=$SRC/config/simuconf.tab
cp -f $L/build/$CE/simutrans/simutrans.exe $D/cfg-C.exe; cp -f $L/build/$DE/simutrans/simutrans.exe $D/cfg-D.exe
setpak() { rm -f "$SC"; cp "$ORIG" "$SC"; [ -n "$1" ] && printf '\n# lab case\nxr32_images = %s\n' "$1" >> "$SC"; }
setuser() { rm -f $D/simuconf.tab; [ -n "$1" ] && printf 'xr32_images = %s\n' "$1" > $D/simuconf.tab; }
run() { # label exe envvalue
  local O=$L/out/cfg-$1; rm -rf "${O:?}"; mkdir -p $O
  local P="frames:40;call:closeall;frames:4;nightids:w;nightraw:0,4"
  { echo "case=$1 exe=$2 sha256=$(sha256sum < $D/$2.exe | cut -c1-64) SIMUTRANS_XR32=${3:-unset}"; echo "pak simuconf tail: $(tail -1 $SC)"; echo "user simuconf: $(cat $D/simuconf.tab 2>/dev/null || echo none)"; } > $O/run.txt
  local X=""; [ -n "${3:-}" ] && X="SIMUTRANS_XR32=$3"
  ( cd $D && env -u SIMUTRANS_XR32 $X SDL_VIDEODRIVER=dummy GATE_OUT=$(cygpath -m $O) GATE_PLAN="$P" GATE_AREA=320 timeout 2400 $G -batch \
      -x $(cygpath -m $L/tools/gdbgate.py) --args ./$2.exe -use_workdir -objects pak128.german-b1201 -nosound -nomidi -singleuser -lang en \
      -screensize 1280x800 > $O/gdb.log 2>&1 )
  echo "rc=$?" >> $O/run.txt
  echo "$1: $(tail -1 $O/run.txt) errors $(grep -o '"errors": \[[^]]*\]' $O/state.json 2>/dev/null || echo NO-STATE) $(grep -o '"images_with_night_plane": [0-9]*\|"xr32_slots": [0-9]*' $O/state.json 2>/dev/null | tr '\n' ' ') slot_symbols $(grep -o '"slot_symbols": \[[^]]*\]' $O/state.json 2>/dev/null | tr -d '\n ')"
}
{
  echo "== cfgtest $(date -Is) C=$CE D=$DE beta zip $(sha256sum < $ZIP | cut -c1-16)"
  setuser ""; setpak 1;  run C1 cfg-C ""
  setuser ""; setpak 1;  run C2 cfg-C 0
  setuser ""; setpak ""; run C3 cfg-C ""
  setuser 0;  setpak 1;  run C4 cfg-C ""
  setuser ""; setpak 1;  run C5 cfg-D ""
  setuser ""; setpak ""
  echo "-- night check (wieslet_check.py, arch-01's, read only) on C1 and C5"
  for c in C1 C5; do $PY $LAB/_stlab-xr32-arch-01/tools/wieslet_check.py $(cygpath -m $L/out/cfg-$c) > /dev/null 2>&1; echo "  $c: $(grep -E '^TOTAL|^VERDICT' $L/out/cfg-$c/wieslet_check.txt | tr '\n' ' ')"; done
  O=$L/out/cfg-C1-CONTROL; rm -rf "${O:?}"; cp -r $L/out/cfg-C1 $O
  for f in $O/nightraw/*_day.rgba; do cp -f $f ${f%_day.rgba}_night.rgba; done
  $PY $LAB/_stlab-xr32-arch-01/tools/wieslet_check.py $(cygpath -m $O) > /dev/null 2>&1
  echo "  CONTROL (C1, night plane := day plane): $(grep -E '^VERDICT' $O/wieslet_check.txt)"
  echo "-- C1 vs C5 night dumps byte for byte: $(cd $L/out/cfg-C1/nightraw && for f in *; do cmp -s $f $L/out/cfg-C5/nightraw/$f || echo $f; done | wc -l) files differ of $(ls $L/out/cfg-C1/nightraw | wc -l)"
  echo "CFGTEST_DONE $(date -Is)"
} >> $L/logs/cfgtest.txt 2>&1
