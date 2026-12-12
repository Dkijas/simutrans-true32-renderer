#!/bin/bash
# srv_batch.sh <build names...> - LAB ONLY: tools/srv_gameinfo.py twice per executable (r1, r2), one server at a time on port
# 13401, run folder work/run (pak64, save/srv.sve = tutorial64.sve), then srv_compare2.py against base-sdl3-r1 (graphical r12425).
set -u
L=$LAB/_stlab-xr32-feedback-01; PY="/c/msys64/mingw64/bin/python.exe -I"
O=$L/out/srv; mkdir -p $O
{
  echo "== srv_batch $(date -Is): $*  (save srv.sve sha256 $(sha256sum < $L/work/run/save/srv.sve | cut -c1-16))"
  for n in "$@"; do
    E=$(cygpath -w $L/build/$n/simutrans/simutrans.exe)
    for r in r1 r2; do
      $PY $L/tools/srv_gameinfo.py "$E" "$(cygpath -w $L/work/run)" srv.sve 13401 "$(cygpath -w $O/$n-$r.json)" > $O/$n-$r.stdout 2>&1
      echo "  $n-$r rc=$? exe sha256 $(sha256sum < $L/build/$n/simutrans/simutrans.exe | cut -c1-16) $(tail -1 $O/$n-$r.stdout)"
    done
  done
  $PY $L/tools/srv_compare2.py $O base-sdl3-r1 "$@"
} 2>&1 | tee -a $L/logs/srv-e2e.txt
