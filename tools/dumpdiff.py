"""dumpdiff.py <label> <dump A> <dump B> - READ ONLY. Two ground-tile dumps of the LAB ONLY hook (tools/apply_dump.py):
per record kind ('T' textured, 'B' binary/water, 'A' alpha) the records, the generated tile words and how many of them differ
between A and B, position by position; also how many generated words are opaque special words (0x8000..0x801F) in each.
Fails (exit 1) if the record streams differ in count, kind or length - then the builds did not do the same work."""
import struct, sys


def read_image(b, o):
    x, y, w, h, n = struct.unpack_from("<iiiiI", b, o); o += 20
    words = struct.unpack_from("<%dH" % n, b, o); o += 2 * n
    return words, o


def records(path):
    b = open(path, "rb").read()
    o, out = 0, []
    while o < len(b):
        kind = chr(b[o]); o += 1
        li, o = read_image(b, o); src, o = read_image(b, o); res, o = read_image(b, o)
        out.append((kind, res))
    return out


label, pa, pb = sys.argv[1:4]
A, B = records(pa), records(pb)
if len(A) != len(B) or any(a[0] != b[0] or len(a[1]) != len(b[1]) for a, b in zip(A, B)):
    print("%s: RECORD STREAMS DIFFER (%d vs %d records)" % (label, len(A), len(B)))
    sys.exit(1)
st = {}
for (k, ra), (_, rb) in zip(A, B):
    s = st.setdefault(k, [0, 0, 0, 0, 0])
    s[0] += 1; s[1] += len(ra)
    s[2] += sum(1 for x, y in zip(ra, rb) if x != y)
    s[3] += sum(1 for x in ra if 0x8000 <= x <= 0x801F)
    s[4] += sum(1 for x in rb if 0x8000 <= x <= 0x801F)
tot = sum(v[2] for v in st.values())
print("%s: %s | differing words %d" % (label, " ; ".join("%s rec %d words %d diff %d spA %d spB %d" % (k, *v) for k, v in sorted(st.items())), tot))
