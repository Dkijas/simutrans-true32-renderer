"""verify_rename.py <worktree> <old-ref> <rename-map.txt> [--mutate] - proves a rename commit changes names only.
For every file changed between <old-ref> and the working tree (renames followed), the old text with comments removed,
mapped through rename-map.txt (identifiers) and the file-name map (path strings), must equal the new text with comments
removed, token for token. Comments may differ freely (that part is reviewed by reading the diff).
--mutate: changes one code token in the new text of the first file, which must make the check FAIL (negative control)."""
import re, subprocess, sys

wt, ref, mapfile = sys.argv[1:4]
mutate = next((a.split("=")[1] if "=" in a else "") for a in sys.argv if a.startswith("--mutate")) if any(a.startswith("--mutate") for a in sys.argv) else None
ident = {}
for l in open(mapfile):
    o, rest = l.split(" -> ")
    ident[o] = rest.split(" (")[0]
PATHS = {"stlab_xr32_hook.cci": "xr32_image_renderer.cci", "stlab_xr32_load.cci": "xr32_image_loader.cci",
         "stlab_xr32_zoom.cci": "xr32_image_zoom.cci", "stlab_xr32_linear.h": "srgb_linear.h",
         "stlab_xr32.cc": "xr32_image.cc", "stlab_xr32.h": "xr32_image.h",
         "stlab_xr32_writer.": "xr32_writer.", "stlab_semantic_masks.": "xr32_semantic_masks.",
         "stlab_semantic.": "xr32_semantic.", "stlab_mres_writer.": "mres_writer."}
COMMENT = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\\n])*"', re.S)
TOK = re.compile(r'"(?:\\.|[^"\\\n])*"|[A-Za-z_]\w*|\d[\w.]*|\S')


def git(*a):
    return subprocess.run(["git", "-C", wt] + list(a), capture_output=True, check=True).stdout.decode("latin-1")


def code_tokens(s, is_c, old=False):
    if old:  # path strings first, as the rename tool does
        for a, b in PATHS.items():
            s = s.replace(a, b)
    if is_c:
        s = COMMENT.sub(lambda m: m.group(0) if m.group(0).startswith('"') else " ", s)
    else:
        s = re.sub(r"#[^\n]*", " ", s)
    return TOK.findall(s)


WORD = re.compile(r"\b[A-Za-z_]\w*\b")


def map_old(tokens):  # identifiers, also as words inside string literals (log tags, messages)
    return [WORD.sub(lambda m: ident.get(m.group(0), m.group(0)), t) if t.startswith('"') else ident.get(t, t) for t in tokens]


changes = [l.split("\t") for l in git("diff", "-M", "--name-status", ref).splitlines()]
bad = 0
checked = 0
for i, c in enumerate(changes):
    old, new = (c[1], c[2]) if c[0].startswith("R") else (c[1], c[1])
    is_c = new.endswith((".cc", ".h", ".cci", ".cpp"))
    a = code_tokens(git("show", "%s:%s" % (ref, old)), is_c, old=True)
    b = code_tokens(open("%s/%s" % (wt, new), encoding="latin-1", newline="").read(), is_c)
    if mutate is not None and (new.endswith(mutate) if mutate else i == 0):  # --mutate[=<path suffix>]
        k = len(b) // 2 + next(j for j, t in enumerate(b[len(b) // 2:]) if re.match(r"[A-Za-z_]", t))
        b[k] = b[k] + "_mutant"
    m = map_old(a)
    checked += 1
    ntok = globals().setdefault("ntok", 0) + len(b); globals()["ntok"] = ntok
    if m != b:
        bad += 1
        j = next((j for j, (x, y) in enumerate(zip(m, b)) if x != y), min(len(m), len(b)))
        print("DIFF %s -> %s at token %d: %r vs %r" % (old, new, j, m[j:j + 4], b[j:j + 4]))
print("code tokens compared %d" % ntok)
print("files %d, token streams differing %d -> %s" % (checked, bad, "FAIL" if bad else "PASS"))
sys.exit(1 if bad else 0)
