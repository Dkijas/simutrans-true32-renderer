"""srv_compare2.py <out/srv dir> <reference run> <build names...>: the minimap words a CLIENT receives from each server
(<name>-r1, <name>-r2) against the reference run (a graphical simgraph16 server on the same savegame). Each server must load
the savegame (json "loaded") and be repeatable (r1 == r2); a word that differs from the reference is a pixel the client draws
in another colour."""
import json, os, sys, collections
d, refname, names = sys.argv[1], sys.argv[2], sys.argv[3:]
J = lambda n: json.load(open(os.path.join(d, n + ".json")))
ref = J(refname)["words"]
for n in names:
    a, b = J(n + "-r1"), J(n + "-r2")
    w = a["words"]
    bad = sum(1 for x, y in zip(w, ref) if x != y)
    pairs = collections.Counter((x, y) for x, y in zip(w, ref) if x != y)
    ex = ", ".join("%#06x->%#06x" % k for k, _ in pairs.most_common(3))
    print("%s: loaded %s/%s, r1==r2 %s, %d words; vs %s: %d of 4096 differ (%d distinct colours on the wire%s)" % (
        n, a.get("loaded"), b.get("loaded"), w == b["words"], len(w), refname, bad, len(set(w)),
        "; sent/expected " + ex if ex else ""))
