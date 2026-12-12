#!/bin/bash
# batch1.sh - Standard matrix: BASE r12425 vs stage2 (3 commits) and each intermediate state. Fresh builds. Log logs/batch1.txt
set -u
L=$LAB/_stlab-xr32-feedback-01; B="bash $L/tools/build.sh"
rm -f $L/logs/batch1.done
{
  echo "== batch1 $(date -Is)"
  for be in sdl3 sdl2 gdi none; do $B svn-r12425 base-$be $be 16 0 0; done
  TGT=makeobj $B svn-r12425 base-makeobj none 16 0 0
  for be in sdl3 sdl2 gdi none; do $B stage2/r12425 st2-$be $be 16 0 0; done
  TGT=makeobj $B stage2/r12425 st2-makeobj none 16 0 0
  $B stage2/r12425~2 st2c1-none none 16 0 0
  $B stage2/r12425~2 st2c1-sdl3 sdl3 16 0 0
  $B stage2/r12425~1 st2c2-sdl3 sdl3 16 0 0
  TGT=makeobj $B stage2/r12425~1 st2c2-makeobj none 16 0 0
  echo "-- warning sets (line:col stripped) vs base"
  for p in "st2-sdl3 base-sdl3" "st2-sdl2 base-sdl2" "st2-gdi base-gdi" "st2-none base-none" "st2-makeobj base-makeobj" "st2c1-none base-none" "st2c1-sdl3 base-sdl3" "st2c2-sdl3 base-sdl3" "st2c2-makeobj base-makeobj"; do
    set -- $p; d=$(diff $L/logs/build-$1.warnings $L/logs/build-$2.warnings | grep -c '^[<>]'); echo "  $1 vs $2: $(wc -l < $L/logs/build-$1.warnings) unique, set diff $d"
  done
  echo "-- control: base-none vs base-makeobj (different targets, must differ)"
  echo "  $(diff $L/logs/build-base-none.warnings $L/logs/build-base-makeobj.warnings | grep -c '^[<>]') lines"
  echo "BATCH1_DONE $(date -Is)"
} >> $L/logs/batch1.txt 2>&1
date -Is > $L/logs/batch1.done
