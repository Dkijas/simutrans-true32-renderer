#!/bin/bash
# batch4.sh - XR32 after the naming cleanup (x3r/tip-frozen = R1 names + R2 env aliases + R3 dead declaration)
# vs x3/tip-frozen: fresh builds 32 bit SDL3, 16 bit SDL3, makeobj, dump build; waits for batch3.
# Warning sets are compared after mapping the old file names of x3 onto the new ones (a rename moves the path in every message).
set -u
L=$LAB/_stlab-xr32-feedback-01; B="bash $L/tools/build.sh"
while [ ! -f $L/logs/batch3.done ]; do sleep 20; done
rm -f $L/logs/batch4.done
MAP='s/stlab_xr32_hook\.cci/xr32_image_renderer.cci/g; s/stlab_xr32_load\.cci/xr32_image_loader.cci/g; s/stlab_xr32_zoom\.cci/xr32_image_zoom.cci/g;
 s/stlab_xr32_linear\.h/srgb_linear.h/g; s/stlab_xr32\.cc/xr32_image.cc/g; s/stlab_xr32\.h/xr32_image.h/g; s/stlab_xr32_writer\./xr32_writer./g;
 s/stlab_semantic_masks\./xr32_semantic_masks./g; s/stlab_semantic\./xr32_semantic./g; s/stlab_mres_writer\./mres_writer./g'
{
  echo "== batch4 $(date -Is)"
  $B x3r/tip-frozen x3r-X32-s3 sdl3 32 0 0
  $B x3r/tip-frozen x3r-X16-s3 sdl3 16 0 0
  TGT=makeobj $B x3r/tip-frozen x3r-makeobj none 16 0 0
  $B x3r/tip-frozen d-x3r-X32 sdl3 32 1 0
  echo "-- warning sets: x3r vs x3 (x3 file names mapped to the new ones; identifiers in messages are NOT mapped, so a"
  echo "   difference that is only stlab_->xr32_ in a message is the rename itself)"
  for p in "x3r-X32-s3 x3-X32-s3" "x3r-X16-s3 x3-X16-s3" "x3r-makeobj x3-makeobj"; do
    set -- $p
    sed "$MAP" $L/logs/build-$2.warnings | sort -u > $L/logs/build-$2.warnings.mapped
    echo "  $1 vs $2: $(wc -l < $L/logs/build-$1.warnings) unique, set diff $(diff $L/logs/build-$1.warnings $L/logs/build-$2.warnings.mapped | grep -c '^[<>]')"
    diff $L/logs/build-$1.warnings $L/logs/build-$2.warnings.mapped | sed 's/^/      /'
  done
  echo "BATCH4_DONE $(date -Is)"
} >> $L/logs/batch4.txt 2>&1
date -Is > $L/logs/batch4.done
