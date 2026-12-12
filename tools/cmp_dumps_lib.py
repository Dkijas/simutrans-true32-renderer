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


