"""fix_blank.py <file> <line-after>: delete one blank line directly before the first line equal to <line-after>
that is preceded by three blank lines."""
import sys
p, tgt = sys.argv[1], sys.argv[2]
L = open(p, newline="").read().split("\n")
for i in range(3, len(L)):
    if L[i] == tgt and L[i-1] == L[i-2] == L[i-3] == "":
        del L[i-1]
        open(p, "w", newline="").write("\n".join(L)); print("fixed", p, i); break
else:
    raise SystemExit("not found " + p)
