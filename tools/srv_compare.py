"""srv_compare.py <out/srv dir>: the minimap words a CLIENT receives from each server, against the words a graphical
server (simgraph16, SDL3) sends for the same savegame. A word that differs is a pixel the client draws in another colour."""
import json, os, sys, collections
d = sys.argv[1]
W = lambda n: json.load(open(os.path.join(d, n + ".json")))["words"]
ref = W("base-sdl3-r1")
print("repeatability: " + ", ".join("%s r1==r2 %s" % (n, W(n + "-r1") == W(n + "-r2")) for n in ("base-sdl3", "base-none", "st2-none")))
for n in ("base-none-r1", "st2-none-r1"):
    w = W(n)
    bad = sum(1 for a, b in zip(w, ref) if a != b)
    pairs = collections.Counter((a, b) for a, b in zip(w, ref) if a != b)
    ex = ", ".join("%#06x->%#06x" % k for k, _ in pairs.most_common(3))
    print("%s vs graphical server: %d of 4096 minimap pixels differ (%d distinct colours on the wire; e.g. sent/expected %s)" % (n, bad, len(set(w)), ex or "-"))
