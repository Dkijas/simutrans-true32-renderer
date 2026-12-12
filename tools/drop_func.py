"""drop_func.py <file> <signature-prefix>: remove one top-level function definition (and the doc comment
directly above it, and one following blank line). Fails if the signature is not found exactly once."""
import sys
p, sig = sys.argv[1], sys.argv[2]
L = open(p, newline="").read().split("\n")
idx = [i for i, l in enumerate(L) if l.startswith(sig)]
assert len(idx) == 1, (p, idx)
s = idx[0]
e = s
while L[e] != "}":
    e += 1
if s >= 1 and L[s-1].strip() == "*/":
    while not L[s].lstrip().startswith("/**"):
        s -= 1
if e + 1 < len(L) and L[e+1].strip() == "":
    e += 1
del L[s:e+1]
open(p, "w", newline="").write("\n".join(L))
print("removed %s lines %d..%d" % (p, s + 1, e + 1))
