"""take_head.py <file>...: resolve every conflict block by keeping the HEAD side (the new base). Prints what was dropped."""
import sys
for p in sys.argv[1:]:
    L = open(p, newline="").read().split("\n")
    out, mode, dropped = [], None, 0
    for l in L:
        if l.startswith("<<<<<<< "): mode = "head"; continue
        if l.startswith("=======") and mode == "head": mode = "theirs"; continue
        if l.startswith(">>>>>>> ") and mode == "theirs": mode = None; continue
        if mode == "theirs": dropped += 1; continue
        out.append(l)
    assert mode is None
    open(p, "w", newline="").write("\n".join(out))
    print(p, "dropped", dropped, "lines")
