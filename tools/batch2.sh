#!/bin/bash
# batch2.sh - stage-2 series (5 commits, frozen refs s2/c1..c5), fresh builds, warning sets vs BASE r12425; ground-dump builds.
set -u
L=$LAB/_stlab-xr32-feedback-01; B="bash $L/tools/build.sh"
rm -f $L/logs/batch2.done
{
  echo "== batch2 $(date -Is)"
  for be in sdl3 sdl2 gdi none; do $B s2/c5 s2t-$be $be 16 0 0; done
  TGT=makeobj $B s2/c5 s2t-makeobj none 16 0 0
  for i in 1 2 3 4; do $B s2/c$i s2c$i-none none 16 0 0; $B s2/c$i s2c$i-sdl3 sdl3 16 0 0; done
  $B s2/c3 s2c3-gdi gdi 16 0 0; $B s2/c3 s2c3-sdl2 sdl2 16 0 0
  TGT=makeobj $B s2/c2 s2c2-makeobj none 16 0 0
  $B svn-r12423 d-r12423 sdl3 16 1 1
  $B svn-r12425 d-r12425 sdl3 16 1 0
  $B s2/c5 d-s2t sdl3 16 1 0
  echo "-- warning sets (line:col stripped) vs BASE r12425"
  for p in "s2t-sdl3 base-sdl3" "s2t-sdl2 base-sdl2" "s2t-gdi base-gdi" "s2t-none base-none" "s2t-makeobj base-makeobj" "s2c1-none base-none" "s2c1-sdl3 base-sdl3" "s2c2-none base-none" "s2c2-sdl3 base-sdl3" "s2c2-makeobj base-makeobj" "s2c3-none base-none" "s2c3-sdl3 base-sdl3" "s2c3-gdi base-gdi" "s2c3-sdl2 base-sdl2" "s2c4-none base-none" "s2c4-sdl3 base-sdl3"; do
    set -- $p; echo "  $1 vs $2: $(wc -l < $L/logs/build-$1.warnings) unique, set diff $(diff $L/logs/build-$1.warnings $L/logs/build-$2.warnings | grep -c '^[<>]')"; diff $L/logs/build-$1.warnings $L/logs/build-$2.warnings | sed 's/^/      /'
  done
  echo "BATCH2_DONE $(date -Is)"
} >> $L/logs/batch2.txt 2>&1
date -Is > $L/logs/batch2.done
