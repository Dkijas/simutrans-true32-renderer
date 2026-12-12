"""move_daylights.py <tree>: S2-1 completion - move simgraph16.cc's display_day_lights table (with its comment), unchanged,
into simgraph_palette.h after special_pal, so that simgraph0 can answer the light indices 224..238 as simgraph16 does."""
import os, sys
t = sys.argv[1]
p16 = os.path.join(t, "src/simutrans/display/simgraph16.cc")
ph = os.path.join(t, "src/simutrans/display/simgraph_palette.h")
s = open(p16, newline="").read()
start = s.index("/*\n * special colors during daytime\n */\nstatic rgb888_t display_day_lights[LIGHT_COUNT] = {")
end = s.index("};\n", start) + 3
block = s[start:end]
assert s.count("static rgb888_t display_day_lights") == 1
s = s[:start] + s[end:].lstrip("\n")
# keep two blank lines before the night table comment
s = s.replace("static int night_shift = -1;\n\n\n/*\n * special colors during nighttime", "static int night_shift = -1;\n\n\n/*\n * special colors during nighttime")
open(p16, "w", newline="").write(s)
h = open(ph, newline="").read()
anchor = "};\n\n\n#endif"
assert h.count(anchor) == 1
h = h.replace(anchor, "};\n\n\n" + block + "\n\n#endif", 1)
open(ph, "w", newline="").write(h)
print("moved", len(block), "chars")
