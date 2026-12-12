#!/bin/bash
# run_nospecial.sh - LAB ONLY: nospecial_test.cpp on the frozen stage-2 tree (s2/tip-frozen), plus a MUTANT tree where the
# flag is ignored in the opaque loop (must FAIL). Appends to logs/unit-nospecial.txt.
set -u
L=$LAB/_stlab-xr32-feedback-01; U=$L/tools/unit; W=$L/work/unit-nospecial; GXX=/c/msys64/mingw64/bin/g++.exe
rm -rf "${W:?}"; mkdir -p $W/s2 $W/mut
for t in s2 mut; do git -c core.autocrlf=false -C $L/work/repo archive s2/tip-frozen src/simutrans | tar -x -C $W/$t; done
sed -n '/^const uint32 image_t::rgbtab\[SPECIAL\] = {/,/^};/p' $W/s2/src/simutrans/descriptor/image.cc > $W/rgbtab.inc
# mutant: the opaque special-colour loop ignores nospecial
sed -i 's/\/\/ force non-transparent pixel special/&\n\t\tnospecial = false;/' $W/mut/src/simutrans/descriptor/image.h
grep -c 'nospecial = false;' $W/mut/src/simutrans/descriptor/image.h > $W/mut.count
{
  echo "== nospecial $(date -Is) tree s2/tip-frozen=$(git -C $L/work/repo rev-parse --short s2/tip-frozen) test sha256 $(sha256sum < $U/nospecial_test.cpp | cut -c1-16) rgbtab lines $(wc -l < $W/rgbtab.inc) mutant edits $(cat $W/mut.count)"
  for t in s2 mut; do
    $GXX -std=c++14 -O2 -DCOLOUR_DEPTH=16 -I $W/$t/src/simutrans -I $W $U/nospecial_test.cpp -o $W/ns-$t.exe 2>&1 | grep -E 'error' | head -5
    echo -n "  $t: "; $W/ns-$t.exe; echo "  $t rc=$?"
  done
} 2>&1 | tee -a $L/logs/unit-nospecial.txt
