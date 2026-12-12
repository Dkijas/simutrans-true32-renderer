#!/bin/bash
# batch5.sh - the XR32 series rebuilt after the A1 fix (fix_a1.py: simgraph32_rgb_to_pixval defined before its first use):
#   x3b/a1 (A1 alone), x3b/tip-frozen (A2, before the renames), x3rb/tip-frozen (R1+R2+R3) - fresh builds, waits for batch3.
# Warning sets: x3rb vs x3b with the old file names mapped (a rename moves the path in every message); x3rb 16 bit vs stage 2.
set -u
L=$LAB/_stlab-xr32-feedback-01; B="bash $L/tools/build.sh"
while [ ! -f $L/logs/batch3.done ]; do sleep 20; done
rm -f $L/logs/batch5.done
MAP='s/stlab_xr32_hook\.cci/xr32_image_renderer.cci/g; s/stlab_xr32_load\.cci/xr32_image_loader.cci/g; s/stlab_xr32_zoom\.cci/xr32_image_zoom.cci/g;
 s/stlab_xr32_linear\.h/srgb_linear.h/g; s/stlab_xr32\.cc/xr32_image.cc/g; s/stlab_xr32\.h/xr32_image.h/g; s/stlab_xr32_writer\./xr32_writer./g;
 s/stlab_semantic_masks\./xr32_semantic_masks./g; s/stlab_semantic\./xr32_semantic./g; s/stlab_mres_writer\./mres_writer./g'
{
  echo "== batch5 $(date -Is)"
  $B x3b/a1 x3ba1-X32-s3 sdl3 32 0 0
  $B x3b/tip-frozen x3b-X32-s3 sdl3 32 0 0
  TGT=makeobj $B x3b/tip-frozen x3b-makeobj none 16 0 0
  $B x3rb/tip-frozen x3rb-X32-s3 sdl3 32 0 0
  $B x3rb/tip-frozen x3rb-X32-s2 sdl2 32 0 0
  $B x3rb/tip-frozen x3rb-X32-gdi gdi 32 0 0
  $B x3rb/tip-frozen x3rb-X16-s3 sdl3 16 0 0
  $B x3rb/tip-frozen x3rb-none none 16 0 0
  TGT=makeobj $B x3rb/tip-frozen x3rb-makeobj none 16 0 0
  $B x3rb/tip-frozen d-x3rb-X32 sdl3 32 1 0
  echo "-- warning sets: x3rb vs x3b (x3b file names mapped to the new ones)"
  for p in "x3rb-X32-s3 x3b-X32-s3" "x3rb-makeobj x3b-makeobj"; do
    set -- $p
    sed "$MAP" $L/logs/build-$2.warnings | sort -u > $L/logs/build-$2.warnings.mapped
    echo "  $1 vs $2: $(wc -l < $L/logs/build-$1.warnings) unique, set diff $(diff $L/logs/build-$1.warnings $L/logs/build-$2.warnings.mapped | grep -c '^[<>]')"
    diff $L/logs/build-$1.warnings $L/logs/build-$2.warnings.mapped | sed 's/^/      /'
  done
  echo "-- warning sets: new XR32 vs published XR32 (different bases: r12425+stage2 vs r12423), old file names mapped"
  for p in "x3rb-X32-s3 old-X32-s3" "x3rb-X32-s2 old-X32-s2" "x3rb-X32-gdi old-X32-gdi" "x3rb-X16-s3 old-X16-s3" "x3rb-makeobj old-makeobj"; do
    set -- $p
    sed "$MAP" $L/logs/build-$2.warnings | sort -u > $L/logs/build-$2.warnings.mapped
    echo "  $1 vs $2: $(wc -l < $L/logs/build-$1.warnings) unique, set diff $(diff $L/logs/build-$1.warnings $L/logs/build-$2.warnings.mapped | grep -c '^[<>]')"
    diff $L/logs/build-$1.warnings $L/logs/build-$2.warnings.mapped | sed 's/^/      /'
  done
  echo "-- new XR32 16 bit / headless / makeobj vs stage-2 tip (same base)"
  for p in "x3rb-X16-s3 s2t-sdl3" "x3rb-none s2t-none" "x3rb-makeobj s2t-makeobj"; do
    set -- $p; echo "  $1 vs $2: set diff $(diff $L/logs/build-$1.warnings $L/logs/build-$2.warnings | grep -c '^[<>]')"; diff $L/logs/build-$1.warnings $L/logs/build-$2.warnings | sed 's/^/      /'
  done
  echo "BATCH5_DONE $(date -Is)"
} >> $L/logs/batch5.txt 2>&1
date -Is > $L/logs/batch5.done
