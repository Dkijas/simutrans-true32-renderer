"""adapt_a1.py <simgraph32.cc>: XR32 adaptation to r12424 - gfx->rgb_to_pixval for the 32 bit renderer.
Adds simgraph32_rgb_to_pixval (ARGB8888, the value get_system_color() returned at COLOUR_DEPTH 32 on s2, s3 and w),
puts it in the gfx table after get_pixval_rgb, replaces every get_system_color() call, and rewrites the negative-control
RGB565 round trip with the upstream helpers."""
import sys, re
p = sys.argv[1]
t = open(p, newline="").read()
def rep(old, new, count=1):
    global t
    assert t.count(old) == count, (old, t.count(old))
    t = t.replace(old, new)
rep("static rgb888_t        simgraph32_get_pixval_rgb             (PIXVAL c);\n",
    "static rgb888_t        simgraph32_get_pixval_rgb             (PIXVAL c);\n"
    "static PIXVAL          simgraph32_rgb_to_pixval              (rgb888_t rgb);\n")
rep("\t/*.get_pixval_rgb              =*/ simgraph32_get_pixval_rgb,\n",
    "\t/*.get_pixval_rgb              =*/ simgraph32_get_pixval_rgb,\n"
    "\t/*.rgb_to_pixval               =*/ simgraph32_rgb_to_pixval,\n")
rep("""	return { (uint8)((c >> 16) & 0xFF), (uint8)((c >> 8) & 0xFF), (uint8)(c & 0xFF) };
}
""", """	return { (uint8)((c >> 16) & 0xFF), (uint8)((c >> 8) & 0xFF), (uint8)(c & 0xFF) };
}

static PIXVAL simgraph32_rgb_to_pixval(rgb888_t col)
{
	// rgb888 -> ARGB8888, fully opaque, every channel bit kept
	return 0xFF000000u | ((uint32)col.r << 16) | ((uint32)col.g << 8) | (uint32)col.b;
}
""")
rep(" * the output width, and that difference lives entirely inside\n * get_system_color(), which the backend supplies.",
    " * the output width, and that difference lives entirely inside\n * simgraph32_rgb_to_pixval().")
n = t.count("get_system_color(")
t = t.replace("get_system_color(", "simgraph32_rgb_to_pixval(")
rep("while(  src < end  ) { *dest++ = rgb565_to_screen_colour( screen_colour_to_rgb565( *src++ ) ); }",
    "while(  src < end  ) { *dest++ = simgraph32_rgb_to_pixval( rgb565_to_rgb888( rgb888_to_rgb565( simgraph32_get_pixval_rgb( *src++ ) ) ) ); }")
open(p, "w", newline="").write(t)
print("replaced", n, "get_system_color calls")
