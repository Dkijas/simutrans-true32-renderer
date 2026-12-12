#!/bin/bash
# batch3.sh - XR32 rebased on stage 2 (x3/tip-frozen) vs the published XR32 candidate (pub/trunk-integration-r12423):
# fresh builds 32 bit SDL3/SDL2/GDI, 16 bit SDL3, plus the dump build; waits for batch2.
set -u
L=$LAB/_stlab-xr32-feedback-01; B="bash $L/tools/build.sh"
while [ ! -f $L/logs/batch2.done ]; do sleep 20; done
rm -f $L/logs/batch3.done
{
  echo "== batch3 $(date -Is)"
  $B x3/tip-frozen x3-X32-s3 sdl3 32 0 0
  $B x3/tip-frozen x3-X16-s3 sdl3 16 0 0
  $B x3/tip-frozen x3-X32-s2 sdl2 32 0 0
  $B x3/tip-frozen x3-X32-gdi gdi 32 0 0
  $B x3/tip-frozen x3-none none 16 0 0
  TGT=makeobj $B x3/tip-frozen x3-makeobj none 16 0 0
  REV=12423 $B pub/trunk-integration-r12423 old-X32-s3 sdl3 32 0 1
  REV=12423 $B pub/trunk-integration-r12423 old-X16-s3 sdl3 16 0 1
  REV=12423 $B pub/trunk-integration-r12423 old-X32-s2 sdl2 32 0 1
  REV=12423 $B pub/trunk-integration-r12423 old-X32-gdi gdi 32 0 1
  REV=12423 TGT=makeobj $B pub/trunk-integration-r12423 old-makeobj none 16 0 1
  $B x3/tip-frozen d-x3-X32 sdl3 32 1 0
  REV=12423 $B pub/trunk-integration-r12423 d-old-X32 sdl3 32 1 1
  echo "-- warning sets (line:col stripped): new XR32 vs old XR32 (different bases: r12425+stage2 vs r12423)"
  for p in "x3-X32-s3 old-X32-s3" "x3-X16-s3 old-X16-s3" "x3-X32-s2 old-X32-s2" "x3-X32-gdi old-X32-gdi" "x3-makeobj old-makeobj"; do
    set -- $p; echo "  $1 vs $2: $(wc -l < $L/logs/build-$1.warnings) unique, set diff $(diff $L/logs/build-$1.warnings $L/logs/build-$2.warnings | grep -c '^[<>]')"; diff $L/logs/build-$1.warnings $L/logs/build-$2.warnings | sed 's/^/      /'
  done
  echo "-- new XR32 16 bit vs stage-2 tip 16 bit (same base)"
  for p in "x3-X16-s3 s2t-sdl3" "x3-none s2t-none" "x3-makeobj s2t-makeobj"; do
    set -- $p; echo "  $1 vs $2: set diff $(diff $L/logs/build-$1.warnings $L/logs/build-$2.warnings | grep -c '^[<>]')"; diff $L/logs/build-$1.warnings $L/logs/build-$2.warnings | sed 's/^/      /'
  done
  echo "BATCH3_DONE $(date -Is)"
} >> $L/logs/batch3.txt 2>&1
date -Is > $L/logs/batch3.done
