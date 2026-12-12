#!/bin/bash
# run_msgword.sh - LAB ONLY. msgword_test.cpp against frozen trees: 16 bit on s2/tip-frozen, 32 bit on x3r/tip-frozen,
# plus the MUTANT controls and r12425's expressions at 32 bit. Appends to logs/unit-msgword.txt with the test sha.
set -u
L=$LAB/_stlab-xr32-feedback-01; U=$L/tools/unit; W=$L/work/unit-trees
GXX=/c/msys64/mingw64/bin/g++.exe
SHA=$(sha256sum < $U/msgword_test.cpp | cut -c1-16)
rm -rf $W; mkdir -p $W/s2 $W/x3r
git -c core.autocrlf=false -C $L/work/repo archive s2/tip-frozen src/simutrans | tar -x -C $W/s2
git -c core.autocrlf=false -C $L/work/repo archive x3r/tip-frozen src/simutrans | tar -x -C $W/x3r
run() {  # <label> <tree> <depth> [define]
  local exe=$W/mw-$1.exe
  $GXX -std=c++14 -O2 -I $W/$2/src/simutrans -DCOLOUR_DEPTH=$3 ${4:+-D$4} $U/msgword_test.cpp -o $exe || { echo "$1: COMPILE FAIL"; return; }
  $exe; echo "$1 rc=$?"
}
{
  echo "== msgword rerun $(date -Is), test sha256 $SHA; trees s2/tip-frozen=$(git -C $L/work/repo rev-parse --short s2/tip-frozen) x3r/tip-frozen=$(git -C $L/work/repo rev-parse --short x3r/tip-frozen)"
  run s2-16 s2 16
  run s2-16-MUTANT s2 16 MUTANT
  run x3r-32 x3r 32
  run x3r-32-MUTANT x3r 32 MUTANT
  run x3r-32-R12425 x3r 32 R12425_CODE
} 2>&1 | grep -v 'mismatch c=\|mismatch s=' >> $L/logs/unit-msgword.txt
tail -12 $L/logs/unit-msgword.txt
