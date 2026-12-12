"""ident16_mask.py <out> - 16-bit framebuffer comparisons with the status bar band masked, and the status-bar digit per run.
Frames are 1280x800 RGB565 (+12-byte trailer, compared too outside the mask). Band masked: rows 784..799 (status bar text).
Reports per pair and save: frames identical unmasked / identical masked, and for the masked differences the pixel count.
CONTROL: the masked comparison must still see the zoomed-out outside-map repaint (x3rb-X16-s3 vs s2t-sdl3 at z10/z13)."""
import glob, hashlib, os, sys
O = sys.argv[1]; W, H = 1280, 800; Y0 = 784

def frames(d): return sorted(os.path.basename(p) for p in glob.glob(os.path.join(O, d, "fb16_*.raw")))
def load(d, f): return open(os.path.join(O, d, f), "rb").read()
def masked(b):
    return b[:2 * Y0 * W] + b[2 * H * W:]
def digit(b):
    rows = [b[2 * (y * W + 140):2 * (y * W + 156)] for y in range(785, 797)]
    return hashlib.sha256(b"".join(rows)).hexdigest()[:8]

print("-- status-bar digit region (x 140..155, y 785..796) hash of z7-l0a, per run (tflat)")
for d in sorted(glob.glob(os.path.join(O, "i16*-tflat*"))):
    d = os.path.basename(d)
    if os.path.exists(os.path.join(O, d, "fb16_z7-l0a.raw")): print("  %-28s %s" % (d, digit(load(d, "fb16_z7-l0a.raw"))))

def cmp(a, b, save, label=""):
    da, db = "i16-%s-%s" % (a, save), "i16-%s-%s" % (b, save)
    fs = frames(db); un = ms = 0; dif = []
    for f in fs:
        A, B = load(da, f), load(db, f)
        un += A == B
        if masked(A) == masked(B): ms += 1
        else:
            n = sum(1 for i in range(0, 2 * Y0 * W, 2) if A[i:i + 2] != B[i:i + 2]); dif.append("%s:%d" % (f[5:-4], n))
    print("  %-11s vs %-11s on %-9s: unmasked %2d/%d, masked %2d/%d%s%s" % (a, b, save, un, len(fs), ms, len(fs),
          "; masked differences (px): " + " ".join(dif) if dif else "", label))
    return ms, len(fs)

print("-- comparisons with rows 784..799 masked")
for save in ["px40scene", "tpyr", "tflat"]:
    cmp("base-sdl3b", "base-sdl3", save, "  [A/A]")
    cmp("s2t-sdl3", "base-sdl3", save)
    cmp("x3rb-X16-s3", "old-X16-s3", save, "  [C16 vs D16]")
    cmp("x3rb-X16-s3", "s2t-sdl3", save, "  [C16 vs B]")
    cmp("old-X16-s3", "r12423-sdl3", save, "  [D16 vs A0]")
    cmp("r12423-sdl3", "base-sdl3", save, "  [A0 vs A: upstream]")
print("-- repeat runs on tflat against run #1 of the same exe (masked / unmasked)")
for e in ["x3rb-X16-s3", "old-X16-s3", "s2t-sdl3"]:
    for n in (2, 3):
        a, b = "i16r-%s-tflat-%d" % (e, n), "i16r-%s-tflat-1" % e
        if not os.path.isdir(os.path.join(O, a)): continue
        fs = frames(b)
        un = sum(load(a, f) == load(b, f) for f in fs); ms = sum(masked(load(a, f)) == masked(load(b, f)) for f in fs)
        print("  %s #%d vs #1: unmasked %d/%d, masked %d/%d" % (e, n, un, len(fs), ms, len(fs)))
