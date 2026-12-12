"""idcmp.py <label> <prefix A> <prefix B> - READ ONLY. The XR32 identity captures of tools/idcap.sh (<prefix>-T-N, -T-NK, -W,
-DN; each a folder of CSV rows = SHA-256 of one image / tile area and step) compared row by row, A against B. A capture missing
on either side, or a different row count, is a FAIL. Prints one line per capture and a total; exit 1 if any row differs."""
import csv, glob, os, sys

label, pa, pb = sys.argv[1:4]
total = diff = 0
bad = False
parts = []
for run in ("T-N", "T-NK", "W", "DN"):
    da, db = pa + "-" + run, pb + "-" + run
    fa = sorted(os.path.basename(f) for f in glob.glob(os.path.join(da, "*.csv")) if os.path.basename(f) != "fittest.csv")
    fb = sorted(os.path.basename(f) for f in glob.glob(os.path.join(db, "*.csv")) if os.path.basename(f) != "fittest.csv")
    if not fa or fa != fb:
        parts.append("%s MISSING (A %d files, B %d files)" % (run, len(fa), len(fb)))
        bad = True
        continue
    n = d = 0
    for f in fa:
        ra = list(csv.reader(open(os.path.join(da, f))))[1:]
        rb = list(csv.reader(open(os.path.join(db, f))))[1:]
        if len(ra) != len(rb):
            bad = True
        n += max(len(ra), len(rb))
        d += sum(1 for x, y in zip(ra, rb) if x != y) + abs(len(ra) - len(rb))
    parts.append("%s rows %d differing %d" % (run, n, d))
    total += n
    diff += d
print("%s: %s | TOTAL rows %d differing %d%s" % (label, " | ".join(parts), total, diff, " (MISSING/SHAPE)" if bad else ""))
sys.exit(1 if bad or diff else 0)
