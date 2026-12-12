#!/bin/bash
# mk_patches.sh - deliver/patches/S2-*.diff from the frozen stage-2 commits, `svn diff` layout (Index: line, -p0, LF), hashed.
# Checks on FRESH copies of the r12425 SVN export (work/svn-r12425):
#   alone   each patch on r12425 by itself (rc, fuzz, offset)
#   series  S2-1..S2-5 in order; the result must equal `git archive s2/tip-frozen` byte for byte (diff -r)
#   CONTROL S2-1 with one context line altered must fuzz or fail
set -u
L=$LAB/_stlab-xr32-feedback-01; O=$L/deliver/patches; T=$L/out/apply; mkdir -p $O; rm -rf "${T:?}"; mkdir -p $T
G="git -C $L/work/repo -c core.autocrlf=false"
BASE=$L/work/svn-r12425
mk() { # from to file
  $G diff --no-prefix --no-color -U3 $1 $2 | awk '/^diff --git / { print "Index: " $3; print "==================================================================="; next } /^index / { next } /^new file mode/ { next } { print }' > $O/$3
}
mk svn-r12425 s2/c1 S2-1-simgraph0-full-colour-palette.diff
mk s2/c1 s2/c2 S2-2-nospecial-flag.diff
mk s2/c2 s2/c3 S2-3-drop-get_system_color-RGB555-guard.diff
mk s2/c3 s2/c4 S2-4-simmesg-colour-through-gfx.diff
mk s2/c4 s2/c5 S2-5-gameinfo-without-if-constexpr.diff
check() { # patch base-dir label
  rm -rf "${T:?}/x"; cp -r $2 $T/x
  local out; out=$(cd $T/x && patch -p0 --dry-run --verbose < $1 2>&1); local rc=$?
  echo "  $(basename $1) on $3: rc=$rc fuzz=$(echo "$out" | grep -ci fuzz) offset=$(echo "$out" | grep -ci offset) files=$(grep -c '^Index: ' $1) +$(grep -c '^+[^+]' $1)/-$(grep -c '^-[^-]' $1) CR=$(tr -cd '\r' < $1 | wc -c)"
}
{
  echo "== $(date -Is) base $BASE (svn export r12425, LF) tree of svn-r12425 $($G rev-parse --short svn-r12425^{tree})"
  [ -d $BASE/src/simutrans/builder ] && echo "  base has src/simutrans/builder ($(ls $BASE/src/simutrans/builder | wc -l) files)"
  echo "-- each patch alone on r12425"
  for f in $O/S2-*.diff; do check $f $BASE "fresh r12425"; done
  echo "-- the series in order on r12425"
  rm -rf "${T:?}/s"; cp -r $BASE $T/s
  for f in $O/S2-*.diff; do (cd $T/s && patch -p0 --quiet < $f) || echo "  SERIES FAILED at $(basename $f)"; done
  rm -rf "${T:?}/ref"; mkdir -p $T/ref; $G archive s2/tip-frozen src | tar -x -C $T/ref
  echo "  series result vs git archive s2/tip-frozen (src/): $(diff -r $T/s/src $T/ref/src | grep -c '^diff\|^Only in') differences"
  diff -r $T/s/src $T/ref/src | head -5
  echo "-- CONTROL: S2-1 with one context line altered must fuzz or fail"
  awk 'done == 0 && seen && /^ [^ ]/ { print $0 "X"; done = 1; next } /^@@/ { seen = 1 } { print }' $O/S2-1-simgraph0-full-colour-palette.diff > $T/S2-1-mut.diff
  cmp -s $O/S2-1-simgraph0-full-colour-palette.diff $T/S2-1-mut.diff && echo "  CONTROL INVALID (mutant identical)"
  check $T/S2-1-mut.diff $BASE "fresh r12425 (mutant)"
  echo "-- CONTROL: the series check must see a missing patch (S2-5 left out)"
  rm -rf "${T:?}/m"; cp -r $BASE $T/m
  for f in $O/S2-[1-4]-*.diff; do (cd $T/m && patch -p0 --quiet < $f); done
  echo "  4-patch series vs s2/tip-frozen: $(diff -r $T/m/src $T/ref/src | grep -c '^diff\|^Only in') differences"
  echo "-- SHA256"
  ( cd $O && for f in S2-*.diff; do echo "$(sha256sum < $f | cut -c1-64)  $f  bytes=$(stat -c %s $f) lines=$(wc -l < $f)"; done > SHA256SUMS; cat SHA256SUMS )
} | tee $L/logs/patches.txt
rm -rf "${T:?}/x" "${T:?}/s" "${T:?}/m" "${T:?}/ref"
