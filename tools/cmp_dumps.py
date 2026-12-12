"""cmp_dumps.py <base> <legacy16> <r12411> [<other label=path> ...] -- READ ONLY. Compares the engine's own generated terrain tiles
(LEGACY16 lab dump hook: per call kind 'T' textured / 'B' binary water / 'A' alpha, then light map, source, result as raw RLE words)
of r12377-equivalent BASE (r12387, ground_desc.cc unchanged since r12238), LEGACY16-SC (r12387 + the fix) and r12411 (prissi's r12388),
and optionally more dumps that must equal r12411 (the trial merge, 16 and 32 bit).
All builds produce the same records in the same order with the same RLE layout (the result is a copy of the light map), so the
result words are compared position by position.
  K  = result words where LEGACY16-SC != BASE (the pixels whose inputs held an opaque special key)
  per kind: records, result words, words r12411 != BASE (inside K / outside K), r12411 == LEGACY16 inside K, max channel level
  difference r12411 vs LEGACY16, result words that are opaque special words (0x8000..0x801E) in each build,
  'B': words where the light word is 0 (r12377 keeps black there; r12388 copies the texture)."""
import struct, sys
import numpy as np


def read_image(b, o):
    x, y, w, h, n = struct.unpack_from("<iiiiI", b, o); o += 20
    words = np.frombuffer(b, "<u2", n, o).astype(np.uint32); o += 2 * n
    return words, o


def records(path):
    b = open(path, "rb").read()
    o, out = 0, []
    while o < len(b):
        kind = chr(b[o]); o += 1
        li, o = read_image(b, o); src, o = read_image(b, o); res, o = read_image(b, o)
        out.append((kind, li, res))
    return out


def pixel_mask(words):
    """True at the colour words of an RLE image (not at the run/clear control words)"""
    m = np.zeros(len(words), bool)
    i, n = 0, len(words)
    while i < n:
        i += 1                     # first clear run of the row
        while i < n:
            run = int(words[i]) & 0x7FFF; i += 1
            m[i:i + run] = True; i += run
            c = int(words[i]) if i < n else 0; i += 1
            if c == 0:
                break
    return m


def lv(w):
    return np.stack([(w >> 10) & 31, (w >> 5) & 31, w & 31])


B, L16, U = records(sys.argv[1]), records(sys.argv[2]), records(sys.argv[3])
others = [(a.split("=", 1)[0], records(a.split("=", 1)[1])) for a in sys.argv[4:]]
assert len(B) == len(L16) == len(U), (len(B), len(L16), len(U))
st = {}
for idx, ((kb, lb, rb), (kl, ll, rl), (ku, lu, ru)) in enumerate(zip(B, L16, U)):
    assert kb == kl == ku and len(rb) == len(rl) == len(ru), idx
    s = st.setdefault(kb, dict(rec=0, recdiff=0, words=0, K=0, u_ne_b=0, u_ne_b_inK=0, u_ne_b_outK=0, u_eq_l_inK=0, maxlev=0,
                               spec_b=0, spec_l=0, spec_u=0, newspec_u=0, light0=0, light0_diff=0))
    pm = pixel_mask(rb)
    s["rec"] += 1; s["words"] += int(pm.sum())
    K = (rl != rb) & pm
    d = (ru != rb) & pm
    s["recdiff"] += int(d.any())
    s["K"] += int(K.sum()); s["u_ne_b"] += int(d.sum()); s["u_ne_b_inK"] += int((d & K).sum()); s["u_ne_b_outK"] += int((d & ~K).sum())
    s["u_eq_l_inK"] += int(((ru == rl) & K).sum())
    both = K & (ru < 0x8000) & (rl < 0x8000)
    if both.any():
        s["maxlev"] = max(s["maxlev"], int(np.abs(lv(ru[both]).astype(int) - lv(rl[both]).astype(int)).max()))
    sp = lambda r: (r >= 0x8000) & (r < 0x8000 + 31) & pm
    s["spec_b"] += int(sp(rb).sum()); s["spec_l"] += int(sp(rl).sum()); s["spec_u"] += int(sp(ru).sum())
    s["newspec_u"] += int((sp(ru) & ~sp(rb)).sum())
    if kb == "B":
        z = (lb == 0) & pm
        s["light0"] += int(z.sum()); s["light0_diff"] += int((z & d).sum())
for k in sorted(st):
    s = st[k]
    print("  %s: records %d (r12411 != base in %d), colour words %d | K (LEGACY16 != base) %d | r12411 != base %d (in K %d, outside K %d) | "
          "in K r12411 == LEGACY16 %d, max level %d | opaque special words in result: base %d, LEGACY16 %d, r12411 %d (new in r12411 %d)%s"
          % (k, s["rec"], s["recdiff"], s["words"], s["K"], s["u_ne_b"], s["u_ne_b_inK"], s["u_ne_b_outK"], s["u_eq_l_inK"], s["maxlev"],
             s["spec_b"], s["spec_l"], s["spec_u"], s["newspec_u"],
             (" | light word 0: %d, of which r12411 != base %d" % (s["light0"], s["light0_diff"])) if k == "B" else ""))
for name, R in others:
    assert len(R) == len(U), name
    nd = sum(int((r[2] != u[2]).any()) for r, u in zip(R, U))
    print("  %s vs r12411: records differing %d of %d" % (name, nd, len(U)))
