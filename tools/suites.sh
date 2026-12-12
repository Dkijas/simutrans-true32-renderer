#!/bin/bash
# suites.sh <exe names...> - feedback-01 copy of _stlab-xr32-arch-01/tools/suites.sh: the automated-tests scenario (pak64,
# tests/ of svn-r12425, identical tree c911ea7d in s2/tip-frozen, x3/tip-frozen, x3r/tip-frozen and r12423) on build/<name>.
# Control first: one injected failing test must FAIL. Run folder work/run-suite = a copy of work/run (pak64), NOT shared with
# the server tests (work/run). -singleuser: nothing touches the user's Documents. Output out/suite-<label>/, logs/suites.txt.
set -u
N=$LAB/_stlab-xr32-feedback-01
R=$N/work/run-suite; W=$N/work/suite-exes; mkdir -p $W $N/out
[ -d $R ] || { cp -r $N/work/run $R; rm -rf $R/save; }
EXES="$@"; for e in $EXES; do cp -f $N/build/$e/simutrans/simutrans.exe $W/$e.exe; done
TESTS=$N/work/tests-src; rm -rf "${TESTS:?}"; mkdir -p $TESTS; git -C $N/work/repo archive svn-r12425 tests | tar -x -C $TESTS
for b in s2/tip-frozen x3/tip-frozen x3r/tip-frozen; do [ "$(git -C $N/work/repo rev-parse $b:tests)" = "$(git -C $N/work/repo rev-parse svn-r12425:tests)" ] || { echo "tests of $b differ from r12425: STOP"; exit 1; }; done
CT=$N/work/tests-control; rm -rf "${CT:?}"; cp -r $TESTS/tests $CT
/c/msys64/mingw64/bin/python.exe -I - "$(cygpath -m $CT)" <<'PY'
import os, sys
p = os.path.join(sys.argv[1], "all_tests.nut")
t = open(p, newline="").read()
marker = "all_tests <- ["
assert t.count(marker) == 1
nl = "\r" + "\n" if ("\r" + "\n") in t else "\n"
fn = "function test_lab_negative_control()" + nl + "{" + nl + "\tASSERT_EQUAL(1, 2)" + nl + "}" + nl + nl
open(p, "w", newline="").write(t.replace(marker, fn + marker + nl + "\ttest_lab_negative_control,", 1))
print("control written")
PY
suite() { # label exe tests
  local LABEL=$1 EXE=$2 T=$3
  rm -rf $R/pak/scenario/automated-tests $R/save $R/settings.xml $R/squirrel_types_scenario.awk $R/script-scenario.log
  mkdir -p $R/pak/scenario; cp -r "$T" $R/pak/scenario/automated-tests
  local EXPECT=$(sed -n '/^all_tests <- \[/,/^\]/p' $R/pak/scenario/automated-tests/all_tests.nut | grep -c '^\s*test_')
  local OUT=$N/out/suite-$LABEL; rm -rf "${OUT:?}"; mkdir -p $OUT
  echo "exe=$EXE sha256=$(sha256sum < $EXE | cut -c1-64) tests_listed=$EXPECT" > $OUT/env.txt
  ( cd $R; env -u SIMUTRANS_XR32 SDL_VIDEODRIVER=dummy timeout 1200 "$EXE" -use_workdir -objects pak -scenario automated-tests -debug 2 -lang en -fps 100 -nosound -nomidi -singleuser > $OUT/suite.out 2> $OUT/suite.err ) &
  local BG=$!
  local V=TIMEOUT
  for i in $(seq 1 240); do
    if grep -aq 'Tests completed successfully\.' $OUT/suite.err; then V=COMPLETED; break; fi
    if grep -aqE 'Assertion failed|Script: Error|^Error: \[|FATAL|ERROR: script' $OUT/suite.err; then V=FAILED; break; fi
    kill -0 $BG 2>/dev/null || { V=DIED; break; }
    sleep 5
  done
  # stop only the game started here: this exact path, in this lane
  powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { \$_.ExecutablePath -eq '$(cygpath -w $EXE)' -and \$_.CommandLine -match 'automated-tests' } | ForEach-Object { Stop-Process -Id \$_.ProcessId -Force }" > /dev/null 2>&1
  wait $BG 2>/dev/null
  local LAST=$(grep -aoE '\[[0-9]+/[0-9]+\]' $OUT/suite.err | tail -1)
  local RV=FAIL; [ $V = COMPLETED ] && [ "$LAST" = "[$EXPECT/$EXPECT]" ] && RV=PASS
  echo "suite $LABEL: $RV ($V, last counter $LAST, tests listed $EXPECT) exe $(sha256sum < $EXE | cut -c1-16)"
}
{
  echo "== suites $(date -Is): tests tree = svn r12425:tests $(git -C $N/work/repo rev-parse svn-r12425:tests)"
  set -- $EXES; suite control-$1 $W/$1.exe $CT
  for e in $EXES; do suite $e $W/$e.exe $TESTS/tests; done
  echo SUITES_DONE
} 2>&1 | tee -a $N/logs/suites.txt
