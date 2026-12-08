"""gdb_server_palette.py - LAB, read only: in a running depth-0 (headless server) executable, which renderer is active and what
gfx->palette_lookup(i) answers for every palette index (get_pixval_rgb is not called: no type information for rgb888_t in a release build; its source returns {0,0,0}). Stops at the first world step (karte_t::step),
evaluates through the game's own function pointers, writes GATE_OUT/server_palette.txt and kills the process."""
import os
import gdb

out = os.environ["GATE_OUT"]
gdb.execute("set pagination off")
gdb.execute("set confirm off")
gdb.Breakpoint("karte_t::step")
gdb.execute("run", to_string=True)
lines = []
g = int(gdb.parse_and_eval("(long long)*(long long*)&'gfx'"))
g0 = int(gdb.parse_and_eval("(long long)&'g_simgraph0'"))
lines.append("gfx=%#x g_simgraph0=%#x same=%s" % (g, g0, g == g0))
same = 0
# the two functions are called by their own symbols (static, but present in the symbol table)
pl = int(gdb.parse_and_eval("(long long)&'simgraph0_palette_lookup(unsigned char)'"))
res = []
for i in range(256):
    v = int(gdb.parse_and_eval("((unsigned short (*)(unsigned char))%d)(%d)" % (pl, i)))
    res.append(v)
    if v == i:
        same += 1
lines.append("palette_lookup(i) == i for %d of 256 indices; e.g. lookup(120)=%d -> read as RGB565 by a client: R=%d G=%d B=%d" % (
    same, res[120], (res[120] >> 11) & 31, (res[120] >> 5) & 63, res[120] & 31))
open(os.path.join(out, "server_palette.txt"), "w").write("\n".join(lines) + "\n")
gdb.execute("kill", to_string=True)
