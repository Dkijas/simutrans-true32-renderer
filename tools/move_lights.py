"""move_lights.py <xr32 palette header> <simgraph32.cc>: copy the display_day_lights/display_night_lights tables
(with the comment between them) out of the old XR32 header into simgraph32.cc, right after '#include <cmath>'."""
import sys
h = open(sys.argv[1], newline="").read()
s = h.index("static rgb888_t display_day_lights")
e = h.index("};", h.index("static rgb888_t display_night_lights")) + 2
block = "\n\n// light colours, owned by this renderer like simgraph16.cc owns its own\n" + h[s:e] + "\n"
p = sys.argv[2]
t = open(p, newline="").read()
anchor = "#include <cmath>\n"
assert t.count(anchor) == 1 and "display_day_lights[LIGHT_COUNT] =" not in t
t = t.replace(anchor, anchor + block, 1)
open(p, "w", newline="").write(t)
print("moved", e - s, "chars")
