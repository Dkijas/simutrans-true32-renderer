"""fix_a1.py <simgraph32.cc> - A1 defined simgraph32_rgb_to_pixval() after its first use (the colour tables near the top of
the file), so 32-bit builds failed with "not declared in this scope". Moves the definition, unchanged, to just before the
"Screen colour tables" section. Nothing else changes."""
import sys

p = sys.argv[1]
s = open(p, newline="", encoding="latin-1").read()
fn = ("static PIXVAL simgraph32_rgb_to_pixval(rgb888_t col)\n{\n\t// rgb888 -> ARGB8888, fully opaque, every channel bit kept\n"
      "\treturn 0xFF000000u | ((uint32)col.r << 16) | ((uint32)col.g << 8) | (uint32)col.b;\n}\n\n")
anchor = "/*\n * ---------------------------------------------------------------------------\n * Screen colour tables, ARGB8888\n"
assert s.count(fn) == 1, "definition not found exactly once"
assert s.count(anchor) == 1, "anchor not found exactly once"
s = s.replace(fn, "")
s = s.replace(anchor, "/// rgb888 -> screen colour: the rgb_to_pixval entry of the gfx table, and every colour table below\n" + fn + "\n" + anchor)
open(p, "w", newline="", encoding="latin-1").write(s)
print("moved")
