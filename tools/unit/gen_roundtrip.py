"""gen_roundtrip.py <tree> <out.cpp> [mutant]: LAB ONLY. Extracts, as text, the RGB565 functions of the tree's own renderers
(simgraph0_get_pixval_rgb, simgraph0_rgb_to_pixval, simgraph16's pixval_to_rgb888 (RGB565 branch) and simgraph16_rgb_to_pixval)
and writes a test: for every 16 bit value v, rgb_to_pixval(get_pixval_rgb(v)) == v and the protocol round trip
rgb888_to_rgb565(get_pixval_rgb(v)) == v, rgb_to_pixval(rgb565_to_rgb888(v)) == v (S2-5's identity claim).
mutant: green masked with 0xF8 in simgraph0_rgb_to_pixval (must fail)."""
import re, sys
tree, out = sys.argv[1], sys.argv[2]
mut = len(sys.argv) > 3
def func(path, name):
    t = open(path, newline="").read().replace("\r\n", "\n")
    m = re.search(r"\n(static )?(inline )?(rgb888_t|PIXVAL) " + re.escape(name) + r"\(([^)]*)\)\n\{\n(.*?)\n\}\n", t, re.S)
    assert m, name
    return m
s0 = tree + "/src/simutrans/display/simgraph0.cc"; s16 = tree + "/src/simutrans/display/simgraph16.cc"
a = func(s0, "simgraph0_get_pixval_rgb"); b = func(s0, "simgraph0_rgb_to_pixval")
c = func(s16, "pixval_to_rgb888"); d = func(s16, "simgraph16_rgb_to_pixval")
cbody = c.group(5); cbody = re.sub(r"#ifdef RGB555.*?#else\n(.*?)#endif", r"\1", cbody, flags=re.S)
bbody = b.group(5).replace("(col.g & 0xFC) << 3", "(col.g & 0xF8) << 3") if mut else b.group(5)
src = '#include <cstdio>\n#include "simcolor.h"\n'
src += "static rgb888_t g0(%s)\n{\n%s\n}\n" % (a.group(4), a.group(5))
src += "static PIXVAL r0(%s)\n{\n%s\n}\n" % (b.group(4), bbody)
src += "static rgb888_t g16(%s)\n{\n%s\n}\n" % (c.group(4), cbody)
src += "static PIXVAL r16(%s)\n{\n%s\n}\n" % (d.group(4), d.group(5))
src += r'''int main() {
	int bad0 = 0, bad16 = 0, badw0 = 0, badw16 = 0;
	for (unsigned v = 0; v < 0x10000; v++) {
		bad0  += r0(g0((PIXVAL)v)) != v;            bad16  += r16(g16((PIXVAL)v)) != v;
		badw0 += rgb888_to_rgb565(g0((PIXVAL)v)) != v  ||  r0(rgb565_to_rgb888((uint16)v)) != v;
		badw16 += rgb888_to_rgb565(g16((PIXVAL)v)) != v  ||  r16(rgb565_to_rgb888((uint16)v)) != v;
	}
	printf("%s: 65536 values; renderer round trip wrong: simgraph0 %d, simgraph16 %d; protocol round trip wrong: simgraph0 %d, simgraph16 %d\n",
		MUT ? "MUTANT" : "CANDIDATE", bad0, bad16, badw0, badw16);
	return (bad0 || bad16 || badw0 || badw16) ? 1 : 0;
}
'''
src = src.replace("MUT ?", "1 ?" if mut else "0 ?")
open(out, "w").write(src)
