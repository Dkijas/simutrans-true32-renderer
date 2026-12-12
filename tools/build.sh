#!/bin/bash
# build.sh (feedback-01 copy of arch-01 build.sh) <ref> <name> <backend sdl2|sdl3|none> <depth 16|32> [dump 0|1] [ole32 1|0] [repo]
# env: XFL=<extra CXX flags, e.g. -DSTLAB_PERF>, REV=<revision label, default 12411>; backend "default" passes no -DSIMUTRANS_BACKEND.
# One FRESH, non-incremental Windows x86_64 build (MSYS2 MinGW-w64) of <ref> of the lab repo (default work/u; for Track X the
# XR32 branches of work/repo): git archive (LF) -> build/src-<name> -> build/<name>; Release, MT ON, static, revision 12423 (REV).
# Recipe of the XR32 release lanes (_stlab-xr32-testing8-final-gate-01/tools/build_win.sh, _stlab-xr32-upstream-convergence-01/
# tools/build_conv.sh). ole32=1 (default): if CMakeLists.txt still links `old32`, the build copy gets exactly the U5 edit (logged),
# because CMake + MinGW cannot link r12411 without it; ole32=0 builds the tree as it is (the U5 control).
# dump=1: the LEGACY16 lab's ground-tile dump hook (_stlab-xr32-upstream-convergence-01/tools/apply_dump.py, LAB ONLY) and
# -DSTLAB_GROUND_DUMP. LAB ONLY. Output build/<name>/, logs/build-<name>.*; one result line on stdout.
set -u
export SOURCE_DATE_EPOCH=1793534400
export TMP=$HOME/AppData/Local/Temp TEMP=$HOME/AppData/Local/Temp
REF=$1 N=$2 BE=$3 D=$4 DUMP=${5:-0} OLE=${6:-1} XFL=${XFL:-} REV=${REV:-12425} TGT=${TGT:-simutrans}   # TGT=makeobj builds the pak tool
BEARG="-DSIMUTRANS_BACKEND=$BE"; [ "$BE" = default ] && BEARG=""   # default: no backend argument, CMake picks its first available one (r12395: sdl3)
L=$LAB/_stlab-xr32-feedback-01
REPO=${7:-$L/work/repo}
G="git -c core.autocrlf=false -C $REPO"
CMAKE=/c/msys64/mingw64/bin/cmake.exe
S=$L/build/src-$N; B=$L/build/$N
rm -rf "${S:?}" "${B:?}"; mkdir -p $S
$G archive $REF | tar -x -C $S
OLEDONE=no
if [ $OLE = 1 ] && grep -q 'ws2_32 winmm old32 mfplat' $S/CMakeLists.txt; then
  sed -i 's/ws2_32 winmm old32 mfplat/ws2_32 winmm ole32 mfplat/' $S/CMakeLists.txt; OLEDONE=yes
fi
XF=""
if [ $DUMP = 1 ]; then /c/msys64/mingw64/bin/python.exe -I $LAB/_stlab-xr32-feedback-01/tools/apply_dump.py "$(cygpath -w $S)" > $L/logs/build-$N.dumphook.txt 2>&1 || { echo "$N: dump hook FAILED"; cat $L/logs/build-$N.dumphook.txt; exit 1; }; XF="-DSTLAB_GROUND_DUMP"; fi
T=ON; [ $D = 16 ] && T=OFF
E=$B/simutrans/simutrans.exe; [ "$TGT" = makeobj ] && E=$B/src/makeobj/makeobj.exe
"$CMAKE" -S $S -B $B -G "MSYS Makefiles" -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_C_COMPILER=C:/msys64/mingw64/bin/cc.exe -DCMAKE_CXX_COMPILER=C:/msys64/mingw64/bin/c++.exe \
  -DCMAKE_MAKE_PROGRAM=C:/msys64/usr/bin/make.exe $BEARG -DSIMUTRANS_MULTI_THREAD=ON \
  -DSIMUTRANS_TRUE32=$T -DSIMUTRANS_USE_REVISION=$REV -DCMAKE_CXX_FLAGS="$XF $XFL" > $L/logs/build-$N.configure.log 2>&1 || { echo "$N: configure FAIL"; tail -5 $L/logs/build-$N.configure.log; exit 1; }
T0=$(date +%s)
"$CMAKE" --build $B --target $TGT -j 8 -- -O > $L/logs/build-$N.log 2>&1; rc=$?
T1=$(date +%s)
if [ -f $E ]; then
  echo "$N ref=$($G rev-parse $REF) tree=$($G rev-parse $REF^{tree} | cut -c1-12) rc=$rc warnings=$(grep -c 'warning:' $L/logs/build-$N.log) size $(stat -c %s $E) sha256 $(sha256sum < $E | cut -c1-64) depth=$D backend=$BE backend_cache=$(grep -m1 "^SIMUTRANS_BACKEND:" $B/CMakeCache.txt | cut -d= -f2) flags=$XFL rev=$REV dump=$DUMP ole32-edit=$OLEDONE build_s=$((T1-T0))"
else
  echo "$N ref=$($G rev-parse $REF) rc=$rc NO EXECUTABLE ole32-edit=$OLEDONE"; grep -m12 -E 'error|undefined reference' $L/logs/build-$N.log | sed 's/^/    /'
fi
grep 'warning:' $L/logs/build-$N.log | sed -E 's/^.*src-[^/]*\///' | sed -E 's/:[0-9]+:[0-9]+:/:/' | sort -u > $L/logs/build-$N.warnings
find $B -name "*.obj" -delete; rm -rf "${S:?}"
