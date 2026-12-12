"""adapt_a2.py <tree>: XR32 adaptation A2 (on stage 2).
 - simcolor.h: FLAGGED_PIXVAL_FLAG_SHIFT is 16 at COLOUR_DEPTH 32 (the flags of a 64 bit FLAGGED_PIXVAL sit at bits 35-39);
   the XR32 helpers superseded by upstream (rgb888_to_rgb565 / rgb565_to_rgb888 + gfx, used by gameinfo.cc and simmesg.cc)
   are removed: screen_colour_to_rgb565, rgb565_to_screen_colour, network_colour_from_screen, screen_colour_from_network,
   flagged_colour_to_saved, saved_to_flagged_colour.
 - simgraph32.cc: display_day_lights comes from simgraph_palette.h now (stage-2 S2-1); its local copy is removed."""
import os, sys
t = sys.argv[1]
p = os.path.join(t, "src/simutrans/simcolor.h")
s = open(p, newline="").read()
old = "/// How far the draw flags of a FLAGGED_PIXVAL sit above bits 19-23, their place in a saved colour word.\n#define FLAGGED_PIXVAL_FLAG_SHIFT (0)\n"
new = ("/// How far the draw flags of a FLAGGED_PIXVAL sit above bits 19-23, their place in a saved colour word.\n"
       "#if defined(COLOUR_DEPTH) && COLOUR_DEPTH == 32\n#	define FLAGGED_PIXVAL_FLAG_SHIFT (16)\n#else\n#	define FLAGGED_PIXVAL_FLAG_SHIFT (0)\n#endif\n")
assert s.count(old) == 1; s = s.replace(old, new)
a = s.index("/*\n * The screen colour is the only one of these three that may change width, so\n")
b = s.index("// Menu colours (they don't change between day and night)")
cut = s[a:b]
for name in ("screen_colour_to_rgb565", "rgb565_to_screen_colour", "network_colour_from_screen", "screen_colour_from_network",
             "flagged_colour_to_saved", "saved_to_flagged_colour"):
    assert name in cut, name
s = s[:a] + s[b:]
open(p, "w", newline="").write(s)
q = os.path.join(t, "src/simutrans/display/simgraph32.cc")
g = open(q, newline="").read()
st = g.index("static rgb888_t display_day_lights[LIGHT_COUNT] = {")
en = g.index("};\n", st) + 3
blk = g[st:en]
assert "0x57, 0x65, 0x6F" in blk and g.count("static rgb888_t display_day_lights") == 1
g = g[:st] + g[en:].lstrip("\n")
g = g.replace("// light colours, owned by this renderer like simgraph16.cc owns its own\n",
              "// night light colours, owned by this renderer like simgraph16.cc owns its own (the day ones are in simgraph_palette.h)\n")
open(q, "w", newline="").write(g)
print("A2 applied: removed %d chars of helpers, %d chars of day lights" % (len(cut), len(blk)))
