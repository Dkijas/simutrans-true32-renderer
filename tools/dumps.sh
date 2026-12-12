#!/bin/bash
# dumps.sh <exe-name>... - ground-tile dumps (LAB ONLY hook) of build/<name> on the 13 paks of the LEGACY16 labs (junctions in
# work/rund, read only). Dumps kept in out/dumps/<exe>__<pak>.bin. Pak identity: sha256 over "size path" of every file. Log logs/dumps.txt
set -u
L=$LAB/_stlab-xr32-feedback-01; R=$L/work/rund; O=$L/out/dumps; mkdir -p $O
PAKS="pak128.german-25c-NK pak128.german-25c-LA pak128.german-25c-AM pak128.german-25c-TA pak64.german pak128.german-25c pak128.german-25c-NK1 pak128.german-25c-LA1 pak128.german-25c-TK pak128.german-25c-TK1 pak128.german-25c-TW pak128.german-25c-LB pak48.Excentrique"
{
  echo "== dumps $(date -Is) exes: $*"
  for e in "$@"; do cp -f $L/build/$e/simutrans/simutrans.exe $R/$e.exe; echo "exe $e sha256 $(sha256sum < $R/$e.exe | cut -c1-64)"; done
  for p in $PAKS; do
    [ -f $O/pakid-$p.txt ] || (cd $R/$p/ && find . -type f -printf '%s %p\n' | LC_ALL=C sort | sha256sum | cut -c1-64 > $O/pakid-$p.txt)
    echo "pak $p identity $(cat $O/pakid-$p.txt)"
    for e in "$@"; do
      f=$O/${e}__$p.bin; rm -f $f
      ( cd $R && env -u SIMUTRANS_XR32 SDL_VIDEODRIVER=dummy STLAB_GROUND_DUMP="$(cygpath -w $f)" timeout 900 ./$e.exe -use_workdir -objects $p -nosound -nomidi -singleuser -lang en > /dev/null 2>&1 ); rc=$?
      echo "  dump $e $p rc=$rc size $(stat -c %s $f 2>/dev/null || echo 0) sha256 $(sha256sum < $f 2>/dev/null | cut -c1-16)"
    done
  done
  echo "DUMPS_DONE $(date -Is)"
} >> $L/logs/dumps.txt 2>&1
