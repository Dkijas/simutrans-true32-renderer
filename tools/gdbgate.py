"""gdbgate.py - drives an UNMODIFIED packaged Simutrans executable under gdb and reads its renderer state.

Started as:  gdb -batch -x gdbgate.py --args <exe> <args...>
Environment:
  GATE_OUT   output directory (state.json, fb_<tag>.raw)
  GATE_PLAN  ';'-separated steps:
               frames:N    let the game draw N more frames (stop at the next N calls of intr_refresh_display)
               zoomto:Z    call the game's own win_change_zoom_factor(false/true) - the zoom key's path - until the
                           zoom index is Z (r12336 table: 7 = 1/1, 11 = 3/8, 12 = 1/4, 13 = 1/8)
               census:TAG  read the whole image table and the XR32 slot table, classify every image REZOOMED at the
                           current zoom (FLAG_REZOOM clear) against the legacy rule: an image is hidden iff
                           floor(base_w*num/den) or floor(base_h*num/den) is 0
               toolbar:TAG read env_t::iconsize and every XR32 slot fitted by fit_img_to_width (fit_num != 0)
               iconsize:T  env_t::iconsize only (any renderer, 16-bit included)
               xr32:TAG    count XR32 slots (image with XR32 data) and those resolved for drawing
               dump:TAG    write the framebuffer (disp_actual_width x disp_height, ARGB words) to fb_TAG.raw
               dayforce:T  switch the game to day (env_t::night_shift = 0, env_t::daynight_level = 0)
               fittest:T   the UI probe's FIT TEST, with the game's own functions: image GATE_ID0 fitted to
                           env_t::iconsize.w and drawn alone at 300,300 on a black 200x200 area at 280,280 ->
                           fittest.csv (iconsize, drawn_rect) + fittest_area.raw (the files tools/mres_check.py reads)
               fitseq:W,.. the UI probe's FIT SEQUENCE: the same, fitted to each width in turn in one process ->
                           fitseq.csv + fitseq<k>_<w>.raw (the files tools/alpha_check.py reads)
               drawall:T   every XR32 image (or GATE_NIGHT_IDS) drawn alone at the current zoom -> drawall_T.csv
               night:L,..  DAY/NIGHT: for each light level, simgraph32_set_daynight_level(L), then every image of
                           GATE_NIGHT_IDS (or every XR32 image) drawn with day/night ON for players 0 and 3, alone on
                           black at 300,300 -> night.csv (level, player, image, drawn rect, sha256 and mean RGB of the
                           200x200 area)
The executable is never changed: gdb only stops at a function the game calls every frame, calls the game's own
functions (zoom, and the simgraph32 drawing functions the probes call), and reads memory. Layouts (x86-64): imd32
176 bytes (x,y,w,h,base_x,base_y,base_w,base_h int16 at 0..14, recode_flags uint8 at 16); stlab_xr32_slot_t 40 bytes
(zoom* 0, img* 8, resolved_player 16, hires_active 24, fit_num 32, fit_den 36).
"""
import hashlib, json, os, struct

import gdb

OUT = os.environ["GATE_OUT"]
PLAN = [s for s in os.environ["GATE_PLAN"].split(";") if s]
NUM = [2, 7, 3, 11, 4, 5, 9, 1, 3, 5, 1, 3, 1, 1]
DEN = [1, 4, 2, 8, 3, 4, 8, 1, 4, 8, 2, 8, 4, 8]
FLAG_ZOOMABLE, FLAG_REZOOM = 4, 8
IMD, SLOT = 176, 40
state = {"steps": [], "errors": []}
gdb.execute("set pagination off")
gdb.execute("set confirm off")
gdb.execute("handle SIGPIPE nostop noprint pass")
inf = None


def mem(addr, n):
    return bytes(inf.read_memory(addr, n))


def sym(name):
    return int(gdb.parse_and_eval("(long long)&'%s'" % name))


def u32(name):
    return struct.unpack("<I", mem(sym(name), 4))[0]


def ptr(name):
    return struct.unpack("<Q", mem(sym(name), 8))[0]


def zoom_index():
    try:
        return u32("zoom_factor32")
    except gdb.error:          # r12377 lane: simgraph16 (16-bit executables) calls it zoom_factor
        return u32("zoom_factor")


def frames(n):
    for _ in range(n):
        gdb.execute("continue", to_string=True)


def imginfo(ids):
    """N5: the table entry (x, y, w, h, base_x, base_y, base_w, base_h, recode_flags) and, on the 32-bit renderer, the
    XR32 slot (has node, hires_active, fit_num, fit_den) of the listed images"""
    is32 = True
    try:
        u32("zoom_factor32")
    except gdb.error:
        is32 = False
    raw = mem(ptr("images"), u32("anz_images") * IMD)
    sl = slots() if is32 else []
    out = []
    for n in ids:
        if is32:
            x, y, w, h, bx, by, bw, bh = struct.unpack_from("<8h", raw, n * IMD)
            fl = raw[n * IMD + 16]
        else:
            x, y, w, h = struct.unpack_from("<4h", raw, n * IMD)
            bw, bh = struct.unpack_from("<hh", raw, n * IMD + 160)
            bx = by = None
            fl = None
        e = {"image": n, "cur": [x, y, w, h], "base": [bx, by, bw, bh], "flags": fl}
        if is32 and n < len(sl):
            e["slot"] = list(sl[n])
        out.append(e)
    return {"imginfo": out}


def tframe(tag):
    """phase 5: wall time of the next frame (from one intr_refresh_display stop to the next), in seconds"""
    import time
    t0 = time.perf_counter()
    gdb.execute("continue", to_string=True)
    return {"tframe": tag, "s": round(time.perf_counter() - t0, 5), "zoom_index": zoom_index()}


def zoomto(z):
    for _ in range(20):
        cur = zoom_index()
        if cur == z:
            return True
        down = "true" if cur < z else "false"   # index grows when zooming OUT
        gdb.execute("call (int)(*(char (*)(char))'win_change_zoom_factor(bool)')(%s)" % ("0" if down == "true" else "1"), to_string=True)
    return zoom_index() == z


VIEWPORT = [None]


def viewport_this():
    """A12 lane: the world's viewport_t pointer, read as 'this' (rcx, Windows x64) at the first call of one of its
    methods; a zoom change makes the game call metrics_updated() if nothing else calls one"""
    if VIEWPORT[0]:
        return VIEWPORT[0]
    names = ["viewport_t::metrics_updated()", "viewport_t::get_viewport_coord(koord const&) const",
             "viewport_t::get_map2d_coord(koord3d const&) const", "viewport_t::get_screen_coord(koord3d const&, koord const&) const"]
    addrs = set(int(gdb.parse_and_eval("(long long)&'%s'" % n)) for n in names)
    bps = [gdb.Breakpoint("*%d" % a, internal=True) for a in addrs]
    z0 = zoom_index()
    try:
        for i in range(80):
            if i == 2:
                # T7: metrics_updated() may be hit inside this very call: gdb then reports it as an error and stays at the breakpoint, 'this' is in rcx, and the abandoned call ends at the next continue
                try:
                    gdb.execute("call (int)(*(char (*)(char))'win_change_zoom_factor(bool)')(0)", to_string=True)
                except gdb.error:
                    if int(gdb.parse_and_eval("(long long)$pc")) in addrs:
                        VIEWPORT[0] = int(gdb.parse_and_eval("(long long)$rcx"))
                        for b in bps:
                            b.enabled = False
                        gdb.execute("continue", to_string=True)
                        break
                    raise
            gdb.execute("continue", to_string=True)
            pc = int(gdb.parse_and_eval("(long long)$pc"))
            if pc in addrs:
                VIEWPORT[0] = int(gdb.parse_and_eval("(long long)$rcx"))
                break
    finally:
        for b in bps:
            b.delete()
    zoomto(z0)
    return VIEWPORT[0]


def lookat(v):
    """A12 lane: lookat:X,Y - centre the view on tile X,Y with the game's own viewport_t::change_world_position(koord,
    0, 0) (the koord, two int16, is passed by value in one register)"""
    x, y = (int(t) for t in v.split(","))
    vp = viewport_this()
    if not vp:
        return {"lookat": v, "error": "viewport not found"}
    k = (x & 0xFFFF) | ((y & 0xFFFF) << 16)
    gdb.execute("call (void)(*(void (*)(void*, int, short, short))&'viewport_t::change_world_position(koord, short, short)')((void*)%d, %d, 0, 0)" % (vp, k), to_string=True)
    return {"lookat": [x, y], "viewport": hex(vp)}


def images():
    n, p = u32("anz_images"), ptr("images")
    raw = mem(p, n * IMD) if n else b""
    out = []
    for i in range(n):
        x, y, w, h, bx, by, bw, bh = struct.unpack_from("<8h", raw, i * IMD)
        fl = raw[i * IMD + 16]
        out.append((x, y, w, h, bx, by, bw, bh, fl))
    return out


SLOT_SYMBOLS = []  # feedback-01: which slot table was read (xr32_slots after the naming cleanup, stlab_slots before)


def slots():
    n = p = None
    for pre in ("xr32_", "stlab_"):
        try:
            n, p = u32(pre + "slots_alloc"), ptr(pre + "slots")
            if pre + "slots" not in SLOT_SYMBOLS:
                SLOT_SYMBOLS.append(pre + "slots")
            break
        except gdb.error:
            continue
    if n is None:
        return []
    if not p or not n:
        return []
    raw = mem(p, n * SLOT)
    out = []
    for i in range(n):
        zp, ip = struct.unpack_from("<QQ", raw, i * SLOT)
        rp = raw[i * SLOT + 16]
        hires, = struct.unpack_from("<I", raw, i * SLOT + 24)
        fn, fd = struct.unpack_from("<ii", raw, i * SLOT + 32)
        out.append((zp, ip, rp, hires, fn, fd))
    return out


def census(tag):
    z = zoom_index(); num, den = NUM[z], DEN[z]
    ims, sl = images(), slots()
    rec = {"tag": tag, "zoom_index": z, "zoom": "%d/%d" % (num, den), "images": len(ims), "xr32_slots": sum(1 for s in sl if s[1])}
    drawn = hidden_rule = artifact = xr_fallback = mism = 0
    examples = []
    for i, (x, y, w, h, bx, by, bw, bh, fl) in enumerate(ims):
        if bw <= 0 or bh <= 0 or not (fl & FLAG_ZOOMABLE) or (fl & FLAG_REZOOM):
            continue                     # no data / not zoomable / not rezoomed at this zoom (not drawn yet)
        drawn += 1
        if num == den:
            continue
        legacy_hidden = (bw * num) // den <= 0 or (bh * num) // den <= 0
        hidden_rule += legacy_hidden
        if legacy_hidden and h > 0:
            artifact += 1
            if len(examples) < 8:
                examples.append({"image": i, "base": [bx, by, bw, bh], "cur": [x, y, w, h]})
        if i < len(sl) and sl[i][1] and not sl[i][0] and sl[i][3] == 0xFFFFFFFF and (x, y, w, h) == (bx, by, bw, bh):
            xr_fallback += 1
        if (not legacy_hidden) and h <= 0:
            mism += 1
    rec.update({"rezoomed_zoomable": drawn, "legacy_rule_hidden": hidden_rule, "drawn_where_legacy_hides": artifact,
                "xr32_unscaled_fallback": xr_fallback, "hidden_where_legacy_draws": mism, "examples": examples})
    # GATE_IDS: images reported one by one (e.g. the catenary masts), so a census cannot pass by not drawing them
    watch = {}
    for t in os.environ.get("GATE_IDS", "").split(","):
        if t.strip().isdigit() and int(t) < len(ims):
            i = int(t); x, y, w, h, bx, by, bw, bh, fl = ims[i]
            watch[i] = {"rezoomed": not (fl & FLAG_REZOOM), "base": [bx, by, bw, bh], "cur": [x, y, w, h],
                        "xr32": bool(i < len(sl) and sl[i][1])}
    rec["watch"] = watch
    return rec


def toolbar(tag):
    raw = mem(sym("env_t::iconsize"), 8)
    iw, ih = struct.unpack("<ii", raw)
    ims, sl = images(), slots()
    fitted = []
    for i, s in enumerate(sl):
        if s[1] and s[4]:
            x, y, w, h, bx, by, bw, bh, fl = ims[i]
            fitted.append({"image": i, "fit": "%d/%d" % (s[4], s[5]), "base": [bw, bh], "cur": [w, h], "hires": s[3] != 0xFFFFFFFF})
    return {"tag": tag, "iconsize": [iw, ih], "fitted_xr32": len(fitted),
            "fitted_sizes": sorted({tuple(f["cur"]) for f in fitted}), "fitted_ratios": sorted({f["fit"] for f in fitted}),
            "hires_used": sum(1 for f in fitted if f["hires"]), "examples": fitted[:6],
            "all": [[f["image"]] + f["base"] + f["cur"] for f in fitted]}


def xr32(tag):
    sl = slots()
    return {"tag": tag, "xr32_slots": sum(1 for s in sl if s[1]), "xr32_resolved": sum(1 for s in sl if s[1] and s[2] != 0xFF)}


def dump(tag):
    w, h, p = u32("disp_actual_width"), u32("disp_height"), ptr("textur")
    pitch = u32("disp_width")
    rows = [mem(p + y * pitch * 4, w * 4) for y in range(h)]
    with open(os.path.join(OUT, "fb_%s.raw" % tag), "wb") as f:
        f.write(struct.pack("<III", 0x424C5453, w, h))
        f.write(b"".join(rows))
    return {"tag": tag, "fb": [w, h]}


FN = {  # the game's own functions, called through typed pointers (names as the symbol table demangles them)
    "pal": ("unsigned int (*)(unsigned char)", "simgraph32_palette_lookup(unsigned char)"),
    "clip": ("void (*)(int, int, int, int, signed char, bool)", "simgraph32_set_clip_rect(int, int, int, int, signed char, bool)"),
    "rect": ("void (*)(int, int, int, int, unsigned int, bool)", "simgraph32_draw_rect(int, int, int, int, unsigned int, bool)"),
    "fit": ("void (*)(unsigned int, short)", "simgraph32_fit_img_to_width(unsigned int, short)"),
    "draw": ("void (*)(unsigned int, int, int, signed char, bool, bool, signed char)",
             "simgraph32_draw_color_img(unsigned int, int, int, signed char, bool, bool, signed char)"),
    "night": ("void (*)(int)", "simgraph32_set_daynight_level(int)"),
    "alpha": ("void (*)(unsigned int, unsigned int, unsigned int, int, int, signed char, unsigned long long, bool, bool, signed char)",
              "simgraph32_draw_rezoomed_img_alpha(unsigned int, unsigned int, unsigned int, int, int, signed char, unsigned long long, bool, bool, signed char)"),
    # consolidation lane: the interface's entry point for an image at its BASE size (gui_image, gui_image_list ...)
    "basedraw": ("void (*)(unsigned int, int, int, signed char, bool, bool, signed char)",
                 "simgraph32_draw_base_img(unsigned int, int, int, signed char, bool, bool, signed char)"),
    # r12377 lane: the theme selector's own call (themeselector.cc:48), for the hot icon_scaling change
    "theme": ("bool (*)(char const*, bool, bool)", "gui_theme_t::themes_init(char const*, bool, bool)"),
}


def fcall(k, *args):
    sig, name = FN[k]
    sig = sig.replace("bool", "char")   # gdb evaluates in C here (no debug info); a bool argument is passed like a char
    return gdb.parse_and_eval("(*(%s)'%s')(%s)" % (sig, name, ", ".join(str(int(a)) for a in args)))


def area(x0, y0, w, h):
    """w x h ARGB words of the framebuffer at x0,y0 (one read of the whole row band)"""
    pitch = u32("disp_width")
    band = mem(ptr("textur") + (y0 * pitch) * 4, h * pitch * 4)
    return b"".join(band[(y * pitch + x0) * 4:(y * pitch + x0 + w) * 4] for y in range(h))


def stlb(path, w, h, data):
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x424C5453, w, h))
        f.write(data)


HASHONLY = os.environ.get("GATE_HASHONLY") == "1"   # corner mission: terrain_/trans_ .bin hold a SHA-256 per area, for byte comparisons between executables
AREA = int(os.environ.get("GATE_AREA", "200"))   # corner mission: 320 so that a 2/1 tile (256 px) fits


def draw_alone(n, width=None, player=0, daynight=False):
    """exactly the probe's fit test: clip to the screen, clear 280,280 200x200 to black, (fit), draw at 300,300"""
    fcall("clip", 0, 0, u32("disp_actual_width"), u32("disp_height"), 0, 0)
    fcall("rect", 280, 280, AREA, AREA, int(fcall("pal", 240)), 0)       # COL_BLACK = 240
    if width is not None:
        fcall("fit", n, width)
    fcall("draw", n, 300, 300, player, 1 if daynight else 0, 1, 0)
    x, y, w, h = struct.unpack("<4h", mem(ptr("images") + n * IMD, 8))
    return (x, y, w, h), area(280, 280, AREA, AREA)


def terrain_ids():
    """A12 lane: the generated ground tiles, from ground_desc.cc's own tables: climate_image[0..7] (7 climates + snow)
    + doubleslope_to_imgnr[dslope] for every dslope < 80 with an image -> [(climate index, dslope, image id)]"""
    ci = struct.unpack("<32I", mem(sym("climate_image"), 4 * 32))
    dn = struct.unpack("<81H", mem(sym("doubleslope_to_imgnr"), 2 * 81))
    out = []
    for c in range(8):
        for ds in range(80):
            if dn[ds] != 255:
                out.append((c, ds, ci[c] + dn[ds]))
    return out


def terraindraw(tag):
    """A12 lane: every generated climate / snow tile drawn alone (day, player 0, the current zoom) by draw_alone ->
    terrain_<tag>.csv (climate index, dslope, image, drawn geometry, xr32 slot) + terrain_<tag>.bin (the 200x200 ARGB
    areas at 280,280, one after the other, in the csv's order)"""
    ids = terrain_ids()
    sl = slots()
    with open(os.path.join(OUT, "terrain_%s.csv" % tag), "w", newline="\n") as f, open(os.path.join(OUT, "terrain_%s.bin" % tag), "wb") as b:
        f.write("climate,dslope,image,x,y,w,h,xr32\n")
        for c, ds, n in ids:
            r, a = draw_alone(n, None, int(os.environ.get("GATE_TPLAYER", "0")), os.environ.get("GATE_TDN") == "1")   # T7: another player, day/night on
            f.write("%d,%d,%d,%d,%d,%d,%d,%d\n" % (c, ds, n, r[0], r[1], r[2], r[3], 1 if n < len(sl) and sl[n][1] else 0))
            b.write(hashlib.sha256(a).digest() if HASHONLY else a)
    return {"terraindraw": tag, "tiles": len(ids), "zoom_index": zoom_index()}


def transdraw(tag):
    """corner mission: climate transitions as display_boden draws them: a generated tile (base climate), then the neighbour climate's tile through
    alpha_corners_image[dslope * 15 + corners - 1] with ALPHA_GREEN | ALPHA_BLUE (the world's draw_alpha, simgraph32_draw_rezoomed_img_alpha). For every case in
    GATE_TRANS (default below): trans_<tag>.csv + trans_<tag>.bin (AREA x AREA ARGB at 280,280, drawn at 300,300, black behind) + trans_<tag>.mask (uint32 words, then the mask image's
    CURRENT 16-bit stream)."""
    ci = struct.unpack("<32I", mem(sym("climate_image"), 4 * 32))
    dn = struct.unpack("<81H", mem(sym("doubleslope_to_imgnr"), 2 * 81))
    alpha = sym("alpha_corners_image")
    pairs = [tuple(int(x) for x in t.split(">")) for t in os.environ.get("GATE_PAIRS", "1>2,4>7").split(",")]
    slopes = [int(x) for x in os.environ.get("GATE_SLOPES", "0,36,28,12,4,1,3,9,27,13,31,37,39,10,30,20,73,54,74").split(",")]
    n = 0
    with open(os.path.join(OUT, "trans_%s.csv" % tag), "w", newline="\n") as f, open(os.path.join(OUT, "trans_%s.bin" % tag), "wb") as b, open(os.path.join(OUT, "trans_%s.mask" % tag), "wb") as mf:
        f.write("ca,cb,dslope,corners,base,over,mask,x,y,w,h,mx,my,mw,mh\n")
        for ca, cb in pairs:
            for ds in slopes:
                if dn[ds] == 255:
                    continue
                for corners in range(1, 16):
                    base, over = ci[ca] + dn[ds], ci[cb] + dn[ds]
                    mask = struct.unpack("<I", mem(alpha + 4 * (ds * 15 + corners - 1), 4))[0]
                    fcall("clip", 0, 0, u32("disp_actual_width"), u32("disp_height"), 0, 0)
                    fcall("rect", 280, 280, AREA, AREA, int(fcall("pal", 240)), 0)
                    fcall("draw", base, 300, 300, 0, 0, 1, 0)
                    fcall("alpha", over, mask, 6, 300, 300, 0, 0, 0, 1, 0)
                    x, y, w, h = struct.unpack("<4h", mem(ptr("images") + over * IMD, 8))
                    mx, my, mw, mh = struct.unpack("<4h", mem(ptr("images") + mask * IMD, 8))
                    rec = mem(ptr("images") + mask * IMD, IMD)
                    ln = struct.unpack_from("<I", rec, 20)[0]
                    bd, zd = struct.unpack_from("<QQ", rec, 24)
                    words = mem(zd if zd else bd, ln * 2)
                    mf.write(struct.pack("<I", ln)); mf.write(words)
                    f.write("%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d\n" % (ca, cb, ds, corners, base, over, mask, x, y, w, h, mx, my, mw, mh))
                    a_ = area(280, 280, AREA, AREA)
                    b.write(hashlib.sha256(a_).digest() if HASHONLY else a_)
                    n += 1
    return {"transdraw": tag, "cases": n, "zoom_index": zoom_index()}


def waterdraw(tag):
    """T7 lane: the generated coast water tiles drawn alone (day, player 0, the current zoom), GATE_WSTAGES (default 0,7) of each slope -> water_<tag>.csv (slope, stage, image, xr32 slot, grid share, sha256 of the area) + water_<tag>.bin (areas, unless GATE_HASHONLY)"""
    wi = struct.unpack("<I", mem(sym("water_image"), 4))[0]
    dn = struct.unpack("<81H", mem(sym("doubleslope_to_imgnr"), 2 * 81))
    ci = struct.unpack("<32I", mem(sym("climate_image"), 4 * 32))
    dss = [d for d in range(80) if dn[d] != 255]
    stages = (ci[0] - wi) // len(dss)
    which = [int(t) for t in os.environ.get("GATE_WSTAGES", "0,7").split(",") if int(t) < stages]
    sl = slots()
    with open(os.path.join(OUT, "water_%s.csv" % tag), "w", newline="\n") as f, open(os.path.join(OUT, "water_%s.bin" % tag), "wb") as b:
        f.write("dslope,stage,image,xr32,lit,on_grid,sha256\n")
        for ds in dss:
            for st in which:
                n = wi + dn[ds] * stages + st
                r, a = draw_alone(n, None, 0, os.environ.get("GATE_TDN") == "1")
                px = struct.unpack("<%dI" % (len(a) // 4), a)
                bg = px[0] & 0xFFFFFF
                lit = [p & 0xFFFFFF for p in px if (p & 0xFFFFFF) != bg]
                grid = sum(1 for p in lit if (p & 0x070707) == 0)
                f.write("%d,%d,%d,%d,%d,%d,%s\n" % (ds, st, n, 1 if n < len(sl) and sl[n][1] else 0, len(lit), grid, hashlib.sha256(a).hexdigest()))
                if not HASHONLY:
                    b.write(a)
    return {"waterdraw": tag, "stages": stages, "slopes": len(dss), "zoom_index": zoom_index()}


def waterslots(tag):
    """corner mission: the generated coast water tiles (A4), per slope: how many of the animation stages carry an XR32 slot. waterslots_<tag>.csv"""
    wi = struct.unpack("<I", mem(sym("water_image"), 4))[0]
    dn = struct.unpack("<81H", mem(sym("doubleslope_to_imgnr"), 2 * 81))
    ci = struct.unpack("<32I", mem(sym("climate_image"), 4 * 32))
    n_slopes = sum(1 for d in range(80) if dn[d] != 255)
    stages = (ci[0] - wi) // n_slopes
    sl = slots()
    with open(os.path.join(OUT, "waterslots_%s.csv" % tag), "w", newline="\n") as f:
        f.write("dslope,stages,xr32\n")
        total = 0
        for d in range(80):
            if dn[d] == 255:
                continue
            ids = [wi + stg + stages * dn[d] for stg in range(stages)]
            x = sum(1 for i in ids if i < len(sl) and sl[i][1])
            total += x
            f.write("%d,%d,%d\n" % (d, stages, x))
    return {"waterslots": tag, "water_image": wi, "stages": stages, "slopes": n_slopes, "with_xr32": total}


def image_info(n):
    x, y, w, h, bx, by, bw, bh, fl = images()[n]
    sl = slots()
    return {"image": n, "base": [bw, bh], "cur": [w, h], "xr32": bool(n < len(sl) and sl[n][1])}


_ID0 = os.environ.get("GATE_ID0") or "-1"
ID0 = int(_ID0) if not _ID0.startswith("find:") else -1
FOUND = {}


def resolve_id0():
    """r12377 lane: image ids depend on the order the FILESYSTEM lists the paks (ext4 is not NTFS), so on Linux the
    fixture's id is found, not assumed: GATE_ID0=find:<sha256 of the 200x200 area>:<w>:<h> = the fixture drawn alone
    fitted to 40 px in the reference (Windows) run. Every image with that base size is drawn the same way; the one
    whose area hashes equal is the fixture. No match -> error (the gate fails, it never measures another image)."""
    global ID0
    if ID0 >= 0:
        return
    _, target, bw, bh = _ID0.split(":")
    bw, bh = int(bw), int(bh)
    tried = 0
    for i, im in enumerate(images()):
        if (im[6], im[7]) != (bw, bh):
            continue
        tried += 1
        r, a = draw_alone(i, 40)
        if hashlib.sha256(a).hexdigest() == target:
            ID0 = i
            FOUND.update({"id0": i, "candidates_tried": tried})
            return
    raise RuntimeError("GATE_ID0 find: no image of base %dx%d draws like the reference (%d tried)" % (bw, bh, tried))


def fittest(tag):
    resolve_id0()
    iw = struct.unpack("<i", mem(sym("env_t::iconsize"), 4))[0]
    r, a = draw_alone(ID0, iw)
    with open(os.path.join(OUT, "fittest.csv"), "w", newline="\n") as f:
        f.write("iconsize,%d\ndrawn_rect,%d,%d,%d,%d\nimage,%d\n" % (iw, r[0], r[1], r[2], r[3], ID0))
    stlb(os.path.join(OUT, "fittest_area.raw"), 200, 200, a)
    return {"tag": tag, "fittest": image_info(ID0), "iconsize": iw, "drawn_rect": list(r)}


def fitseq(widths):
    resolve_id0()
    rows = []
    with open(os.path.join(OUT, "fitseq.csv"), "w", newline="\n") as f:
        f.write("k,width,drawn_x,drawn_y,drawn_w,drawn_h\n")
        for k, w in enumerate(widths):
            r, a = draw_alone(ID0, w)
            f.write("%d,%d,%d,%d,%d,%d\n" % (k, w, r[0], r[1], r[2], r[3]))
            stlb(os.path.join(OUT, "fitseq%d_%d.raw" % (k, w)), 200, 200, a)
            rows.append([w] + list(r))
    return {"fitseq": image_info(ID0), "steps": rows}


def night(levels):
    ids = [int(t) for t in os.environ.get("GATE_NIGHT_IDS", "").split(",") if t.strip().isdigit()]
    if not ids:
        sl = slots()
        ids = [i for i, s in enumerate(sl) if s[1]]
    ims = images()
    ids = [i for i in ids if ims[i][6] > 0 and ims[i][7] > 0]
    with open(os.path.join(OUT, "night_ids.txt"), "w") as f:
        f.write(",".join(str(i) for i in ids))
    with open(os.path.join(OUT, "night.csv"), "w", newline="\n") as f:
        f.write("step,level,player,image,x,y,w,h,sha256,mean_r,mean_g,mean_b,lit_px\n")
        for li, lv in enumerate(levels):
            fcall("night", lv)
            for pl in (0, 3):
                for n in ids:
                    r, a = draw_alone(n, None, pl, True)
                    px = struct.unpack("<%dI" % (len(a) // 4), a)
                    lit = [p for p in px if p & 0xFFFFFF]
                    mr = sum((p >> 16) & 255 for p in lit) / max(len(lit), 1)
                    mg = sum((p >> 8) & 255 for p in lit) / max(len(lit), 1)
                    mb = sum(p & 255 for p in lit) / max(len(lit), 1)
                    f.write("%d,%d,%d,%d,%d,%d,%d,%d,%s,%.3f,%.3f,%.3f,%d\n" % (li, lv, pl, n, r[0], r[1], r[2], r[3],
                            hashlib.sha256(a).hexdigest(), mr, mg, mb, len(lit)))
    fcall("night", 0)
    return {"night_levels": levels, "images": len(ids)}


def uiday(levels):
    """XR32-UI-DAYTIME-01: the same images as night(), drawn with daynight=False (the interface's request) at each
    light level, players 0 and 3 -> uiday.csv. The 16-bit renderer draws such a request in its day colours."""
    ids = [int(t) for t in os.environ.get("GATE_NIGHT_IDS", "").split(",") if t.strip().isdigit()]
    if not ids:
        ids = [i for i, s in enumerate(slots()) if s[1]]
    ims = images()
    ids = [i for i in ids if ims[i][6] > 0 and ims[i][7] > 0]
    with open(os.path.join(OUT, "uiday.csv"), "w", newline="\n") as f:
        f.write("step,level,player,image,x,y,w,h,sha256,lit_px\n")
        for li, lv in enumerate(levels):
            fcall("night", lv)
            for pl in (0, 3):
                for n in ids:
                    r, a = draw_alone(n, None, pl, False)
                    px = struct.unpack("<%dI" % (len(a) // 4), a)
                    f.write("%d,%d,%d,%d,%d,%d,%d,%d,%s,%d\n" % (li, lv, pl, n, r[0], r[1], r[2], r[3],
                            hashlib.sha256(a).hexdigest(), sum(1 for p in px if p & 0xFFFFFF)))
    fcall("night", 0)
    return {"uiday_levels": levels, "images": len(ids)}


def basedraw(tag):
    """N1: every image of GATE_NIGHT_IDS (or every XR32 image) drawn alone at 300,300 through
    simgraph32_draw_base_img (daynight=false, as the interface asks) at the CURRENT world zoom -> basedraw_<tag>.csv"""
    ids = [int(t) for t in os.environ.get("GATE_NIGHT_IDS", "").split(",") if t.strip().isdigit()]
    if not ids:
        ids = [i for i, s in enumerate(slots()) if s[1]]
    ims = images()
    ids = [i for i in ids if ims[i][6] > 0 and ims[i][7] > 0]
    z = zoom_index()
    with open(os.path.join(OUT, "basedraw_%s.csv" % tag), "w", newline="\n") as f:
        f.write("zoom,image,base_w,base_h,sha256,lit_px\n")
        for n in ids:
            fcall("clip", 0, 0, u32("disp_actual_width"), u32("disp_height"), 0, 0)
            fcall("rect", 280, 280, 200, 200, int(fcall("pal", 240)), 0)
            fcall("basedraw", n, 300, 300, 0, 0, 1, 0)
            a = area(280, 280, 200, 200)
            px = struct.unpack("<%dI" % (len(a) // 4), a)
            f.write("%d/%d,%d,%d,%d,%s,%d\n" % (NUM[z], DEN[z], n, ims[n][6], ims[n][7], hashlib.sha256(a).hexdigest(),
                                                sum(1 for p in px if p & 0xFFFFFF)))
    return {"basedraw": tag, "zoom": "%d/%d" % (NUM[z], DEN[z]), "images": len(ids)}


def drawbox(tag):
    """A1: every STRIDE-th image (env GATE_STRIDE, default 10) drawn alone at the current zoom (day, player 0) and the
    bounding box of its lit (non-black) pixels in the 200x200 area, relative to the draw position 300,300
    -> drawbox_<tag>.csv: image, table x,y,w,h, lit box x0,y0,x1,y1 (relative), lit pixel count"""
    stride = int(os.environ.get("GATE_STRIDE", "10"))
    # GATE_TWIN_AT=t: this run holds one I1 twin at id t, so canonical id c is drawn as c + (c >= t); the CSV keeps c
    twin_at = int(os.environ.get("GATE_TWIN_AT", "-1"))
    ims = images()
    z = zoom_index()
    with open(os.path.join(OUT, "drawbox_%s.csv" % tag), "w", newline="\n") as f:
        f.write("zoom,image,base_w,base_h,x,y,w,h,lx0,ly0,lx1,ly1,lit_px\n")
        listed = [int(t) for t in os.environ.get("GATE_NIGHT_IDS", "").split(",") if t.strip().isdigit()]
        if os.environ.get("GATE_XR32_ONLY") == "1":
            listed = [i for i, s in enumerate(slots()) if s[1]]
        for c in (listed or range(0, len(ims) - (1 if twin_at >= 0 else 0), stride)):
            n = c + (1 if twin_at >= 0 and c >= twin_at else 0)
            if ims[n][6] <= 0 or ims[n][7] <= 0:
                continue
            r, a = draw_alone(n, None, 0, False)
            px = struct.unpack("<%dI" % (len(a) // 4), a)
            xs = [i % 200 for i, p in enumerate(px) if p & 0xFFFFFF]
            ys = [i // 200 for i, p in enumerate(px) if p & 0xFFFFFF]
            box = (min(xs) - 20, min(ys) - 20, max(xs) - 20, max(ys) - 20) if xs else (0, 0, -1, -1)
            f.write("%d/%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d\n" % (NUM[z], DEN[z], c, ims[n][6], ims[n][7],
                    r[0], r[1], r[2], r[3], box[0], box[1], box[2], box[3], len(xs)))
    return {"drawbox": tag, "zoom": "%d/%d" % (NUM[z], DEN[z])}


def geo(tag):
    """A1: the geometry (x, y, w, h) of EVERY image at the current world zoom, as the renderer of this executable
    sizes it: each image is drawn once off the visible area (forces its rezoom), then the image table is read.
    32-bit: simgraph32 table (imd32, x,y,w,h int16 at 0..6). 16-bit: simgraph16 table (imd, 176 bytes: x,y,w,h
    int16 at 0..6, base_w, base_h at 160, 162). -> geo_<tag>.csv"""
    is32 = True
    try:
        u32("zoom_factor32")
    except gdb.error:
        is32 = False
    n = u32("anz_images")
    if is32:
        draw = ("void (*)(unsigned int, int, int, signed char, char, char, signed char)",
                "simgraph32_draw_color_img(unsigned int, int, int, signed char, bool, bool, signed char)")
    else:
        draw = ("void (*)(unsigned int, int, int, signed char, char, char, signed char)",
                "simgraph16_draw_color_img(unsigned int, int, int, signed char, bool, bool, signed char)")
    import time
    t0 = time.perf_counter()
    for i in range(n):
        gdb.parse_and_eval("(*(%s)'%s')(%d, -4000, -4000, 0, 1, 0, 0)" % (draw[0], draw[1], i))
    elapsed = time.perf_counter() - t0
    # the same number of calls again, now with nothing left to rezoom: the gdb call cost alone
    t1 = time.perf_counter()
    for i in range(n):
        gdb.parse_and_eval("(*(%s)'%s')(%d, -4000, -4000, 0, 1, 0, 0)" % (draw[0], draw[1], i))
    idle = time.perf_counter() - t1
    raw = mem(ptr("images"), n * 176) if n else b""
    z = zoom_index()
    with open(os.path.join(OUT, "geo_%s.csv" % tag), "w", newline="\n") as f:
        f.write("zoom,image,base_w,base_h,x,y,w,h\n")
        for i in range(n):
            x_, y_, w_, h_ = struct.unpack_from("<4h", raw, i * 176)
            if is32:
                bw, bh = struct.unpack_from("<hh", raw, i * 176 + 12)
            else:
                bw, bh = struct.unpack_from("<hh", raw, i * 176 + 160)
            f.write("%d/%d,%d,%d,%d,%d,%d,%d,%d\n" % (NUM[z], DEN[z], i, bw, bh, x_, y_, w_, h_))
    return {"geo": tag, "zoom": "%d/%d" % (NUM[z], DEN[z]), "images": n, "renderer": 32 if is32 else 16,
            "rezoom_pass_s": round(elapsed, 4), "idle_pass_s": round(idle, 4)}


_SCRATCH = []


def scratch():
    """16 bytes of the game's own heap (malloc), for SDL out-parameters"""
    if not _SCRATCH:
        _SCRATCH.append(int(gdb.parse_and_eval("(long long)(*(void *(*)(unsigned long))'malloc')(64)")))
    return _SCRATCH[0]


def sdlinfo(tag):
    """Phase 4: what SDL3 and the game see of the window (SDL3 statically linked; simsys_s3.cc's static 'window')"""
    win = struct.unpack("<Q", mem(sym("window"), 8))[0]
    p = scratch()
    drv = gdb.parse_and_eval("(char *)(*(char *(*)(void))'SDL_GetCurrentVideoDriver')()").string()
    flags = int(gdb.parse_and_eval("(unsigned long long)(*(unsigned long long (*)(void *))'SDL_GetWindowFlags')((void *)%d)" % win))
    gdb.parse_and_eval("(*(char (*)(void *, int *, int *))'SDL_GetWindowSize')((void *)%d, (int *)%d, (int *)%d)" % (win, p, p + 4))
    gdb.parse_and_eval("(*(char (*)(void *, int *, int *))'SDL_GetWindowSizeInPixels')((void *)%d, (int *)%d, (int *)%d)" % (win, p + 8, p + 12))
    w, h, pw, ph = struct.unpack("<4i", mem(p, 16))
    scale = float(gdb.parse_and_eval("(*(float (*)(void *))'SDL_GetWindowDisplayScale')((void *)%d)" % win))
    dens = float(gdb.parse_and_eval("(*(float (*)(void *))'SDL_GetWindowPixelDensity')((void *)%d)" % win))
    disp = int(gdb.parse_and_eval("(*(unsigned int (*)(void *))'SDL_GetDisplayForWindow')((void *)%d)" % win))
    mode = int(gdb.parse_and_eval("(long long)(*(void *(*)(unsigned int))'SDL_GetCurrentDisplayMode')(%d)" % disp))
    mw, mh = struct.unpack("<ii", mem(mode + 8, 8)) if mode else (0, 0)
    ren = struct.unpack("<Q", mem(sym("renderer"), 8))[0]
    rname = gdb.parse_and_eval("(char *)(*(char *(*)(void *))'SDL_GetRendererName')((void *)%d)" % ren).string() if ren else "-"
    return {"sdl": tag, "driver": drv, "flags": "%#x" % flags, "fullscreen": bool(flags & 0x1),
            "window": [w, h], "pixels": [pw, ph], "display_scale": scale, "pixel_density": dens,
            "display_mode": [mw, mh], "renderer": rname,
            "game_disp": [u32("disp_actual_width"), u32("disp_height")], "zoom_index": zoom_index()}


def call_step(what):
    """Phase 4: the game's own fullscreen toggle (dr_toggle_borderless, the settings' path) or a window resize the way
    a window manager reports it (SDL_SetWindowSize, then SDL sends SDL_EVENT_WINDOW_RESIZED to the game)"""
    if what == "toggle_fullscreen":
        r = int(gdb.parse_and_eval("(short)(*(short (*)(void))'dr_toggle_borderless()')()"))
        return {"call": what, "returned": r}
    if what == "closeall":
        # XR32-TESTING5: the game's own destroy_all_win(true) - closes every window, e.g. the missing-objects notice a
        # loaded save opens, which would otherwise cover part of the world in a framebuffer dump
        gdb.parse_and_eval("(*(void (*)(char))'destroy_all_win(bool)')(1)")   # bool = one byte (x86-64 ABI)
        return {"call": what}
    if what.startswith("resize="):
        w, h = (int(t) for t in what.split("=", 1)[1].split("x"))
        win = struct.unpack("<Q", mem(sym("window"), 8))[0]
        r = int(gdb.parse_and_eval("(*(char (*)(void *, int, int))'SDL_SetWindowSize')((void *)%d, %d, %d)" % (win, w, h))) & 0xFF
        return {"call": what, "returned": r}
    if what.startswith("rederive="):
        # A12-P1 lane (lab twins only): register derived tile A again with derived tile B's recipe (stlab_p1_test_rederive), pairs
        # "A,B" separated by "/"; afterwards A must draw exactly like B
        done = []
        for pair in what.split("=", 1)[1].split("/"):
            a, b = (int(t) for t in pair.split(","))
            gdb.parse_and_eval("(*(void (*)(unsigned int, unsigned int))'stlab_p1_test_rederive(unsigned int, unsigned int)')(%d, %d)" % (a, b))
            done.append([a, b])
        return {"call": "rederive", "pairs": done}
    raise RuntimeError("unknown call " + what)


def sh_step(cmd):
    """Phase 4: a shell command while the game is stopped (xdotool sends real X11 events; they are queued by the X
    server and the game reads them in its next frames)"""
    import subprocess
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60)
    return {"sh": cmd, "rc": r.returncode, "out": (r.stdout + r.stderr).strip()[:400]}


OBJ = []   # consolidation lane: (vehicle name, direction, image id) of the objids step


def objids(names):
    """XR32-IMAGE-IDENTITY-01: the image ids of named vehicles, found the game's way: vehicle_builder_t::get_info(name)
    -> vehicle_desc_t, children[4] = the empty-image list -> its children[d] = image_t, imageid at offset 32 (x86-64:
    children* 0, len 8, x,y,w,h int32 16..28, imageid uint32 32). The image's w,h must equal the image table's base
    size, or the walk is wrong and the gate fails."""
    ims = images()
    out = []
    for name in names:
        desc = int(gdb.parse_and_eval("(long long)(*(void *(*)(char *))'vehicle_builder_t::get_info(char const*)')(\"%s\")" % name))
        if desc == 0:
            raise RuntimeError("no vehicle named %s" % name)
        kids = struct.unpack("<Q", mem(desc, 8))[0]
        lst = struct.unpack("<Q", mem(kids + 4 * 8, 8))[0]
        lkids = struct.unpack("<Q", mem(lst, 8))[0]
        for d in range(8):
            im = struct.unpack("<Q", mem(lkids + d * 8, 8))[0]
            w, h = struct.unpack("<ii", mem(im + 24, 8))
            iid = struct.unpack("<I", mem(im + 32, 4))[0]
            if iid >= len(ims) or (ims[iid][6], ims[iid][7]) != (w, h):
                raise RuntimeError("walk of %s dir %d gave image %d of size %dx%d, table says otherwise" % (name, d, iid, w, h))
            OBJ.append((name, d, iid))
            # the fields image_reader_t's merge compares: len (size_t at 8), x, y, w, h, zoomable (36), data (40)
            ln = struct.unpack("<Q", mem(im + 8, 8))[0]
            x_, y_ = struct.unpack("<ii", mem(im + 16, 8))
            zm = mem(im + 36, 1)[0]
            dp = struct.unpack("<Q", mem(im + 40, 8))[0]
            dh = hashlib.sha256(mem(dp, ln * 2)).hexdigest()[:16] if dp and ln else "-"
            out.append([name, d, iid, "%x" % im, ln, x_, y_, w, h, zm, dh])
    return {"objids": out}


def objdraw(levels):
    """every image of the objids step drawn alone with day/night ON, players 0 and 3, at each light level -> objdraw.csv"""
    with open(os.path.join(OUT, "objdraw.csv"), "w", newline="\n") as f:
        f.write("level,player,name,dir,image,x,y,w,h,sha256,lit_px\n")
        for lv in levels:
            fcall("night", lv)
            for pl in (0, 3):
                for name, d, n in OBJ:
                    r, a = draw_alone(n, None, pl, True)
                    px = struct.unpack("<%dI" % (len(a) // 4), a)
                    f.write("%d,%d,%s,%d,%d,%d,%d,%d,%d,%s,%d\n" % (lv, pl, name, d, n, r[0], r[1], r[2], r[3],
                            hashlib.sha256(a).hexdigest(), sum(1 for p in px if p & 0xFFFFFF)))
    fcall("night", 0)
    return {"objdraw_levels": levels, "slots": len(OBJ)}


def drawall(tag):
    """every image of GATE_NIGHT_IDS (or every XR32 image) drawn alone at the CURRENT zoom (day, player 0):
    drawall_<tag>.csv = image, base and current geometry, lit (non-black) pixels of the 200x200 area"""
    ids = [int(t) for t in os.environ.get("GATE_NIGHT_IDS", "").split(",") if t.strip().isdigit()]
    if not ids:
        ids = [i for i, s in enumerate(slots()) if s[1]]
    with open(os.path.join(OUT, "night_ids.txt"), "w") as f:
        f.write(",".join(str(i) for i in ids))
    ims = images()
    z = zoom_index()
    # r12377 lane: GATE_COLOR=R,G,B also counts the pixels of exactly that colour (the makie mutant's 201,7,133),
    # and every row carries the sha256 of the drawn 200x200 area (BASE r12337 vs CANDIDATE r12377 comparison)
    col = os.environ.get("GATE_COLOR", "")
    cw = None
    if col:
        r_, g_, b_ = (int(t) for t in col.split(","))
        cw = (r_ << 16) | (g_ << 8) | b_
    # testing-6 lane: GATE_DRAWALL_NIGHT=L draws every image with day/night ON at the renderer's light level L
    # (simgraph32_set_daynight_level, as the night step does): night planes, light colours and darkening included
    nl = os.environ.get("GATE_DRAWALL_NIGHT", "")
    if nl:
        fcall("night", int(nl))
    with open(os.path.join(OUT, "drawall_%s.csv" % tag), "w", newline="\n") as f:
        f.write("zoom,image,base_w,base_h,w,h,lit_px,color_px,sha256\n")
        for n in ids:
            r, a = draw_alone(n, None, 0, bool(nl))
            px = struct.unpack("<%dI" % (len(a) // 4), a)
            f.write("%d/%d,%d,%d,%d,%d,%d,%d,%d,%s\n" % (NUM[z], DEN[z], n, ims[n][6], ims[n][7], r[2], r[3],
                                                    sum(1 for p in px if p & 0xFFFFFF),
                                                    sum(1 for p in px if cw is not None and (p & 0xFFFFFF) == cw),
                                                    hashlib.sha256(a).hexdigest()))
    return {"drawall": tag, "zoom": "%d/%d" % (NUM[z], DEN[z]), "images": len(ids)}


def tccraw(tag):
    """XR32-TESTING8-GRAPHICS-ZOOM-01 (TCC-R): every image of GATE_IDS drawn alone on black at the CURRENT zoom for each player of
    GATE_PLAYERS (default 0,3,5), day (or day/night ON at light level GATE_DRAWALL_NIGHT) -> tccraw_<tag>.csv (zoom, level, player,
    image, drawn rect, sha256) + tccraw_<tag>.bin (the AREA x AREA ARGB words of each row, in csv order)"""
    ids = [int(t) for t in os.environ.get("GATE_IDS", "").split(",") if t.strip().isdigit()]
    pls = [int(t) for t in os.environ.get("GATE_PLAYERS", "0,3,5").split(",") if t.strip().isdigit()]
    nl = os.environ.get("GATE_DRAWALL_NIGHT", "")
    if nl:
        fcall("night", int(nl))
    z = zoom_index()
    with open(os.path.join(OUT, "tccraw_%s.csv" % tag), "w", newline="\n") as f, open(os.path.join(OUT, "tccraw_%s.bin" % tag), "wb") as b:
        f.write("zoom,level,player,image,x,y,w,h,sha256\n")
        for pl in pls:
            for n in ids:
                r, a = draw_alone(n, None, pl, bool(nl))
                b.write(a)
                f.write("%d/%d,%s,%d,%d,%d,%d,%d,%d,%s\n" % (NUM[z], DEN[z], nl or "day", pl, n, r[0], r[1], r[2], r[3],
                                                          hashlib.sha256(a).hexdigest()))
    if nl:
        fcall("night", 0)
    return {"tccraw": tag, "zoom": "%d/%d" % (NUM[z], DEN[z]), "images": len(ids), "players": pls, "level": nl or "day"}


gdb.Breakpoint("intr_refresh_display")
if os.environ.get("GATE_ATTACHED"):
    # XR32-TESTING5: gdb was attached (-p) to a game started normally (a scenario's start() does not run when the game
    # is launched under gdb); the process is stopped - continue to the next frame
    gdb.execute("continue", to_string=True)
else:
    gdb.execute("run", to_string=True)
inf = gdb.selected_inferior()
try:
    for step in PLAN:
        k, _, v = step.partition(":")
        if k == "frames":
            frames(int(v))
        elif k == "zoomto":
            ok = zoomto(int(v))
            state["steps"].append({"zoomto": int(v), "reached": ok, "index": zoom_index()})
        elif k == "census":
            state["steps"].append(census(v))
        elif k == "toolbar":
            state["steps"].append(toolbar(v))
        elif k == "xr32":
            state["steps"].append(xr32(v))
        elif k == "dump":
            state["steps"].append(dump(v))
        elif k == "lookat":
            state["steps"].append(lookat(v))
        elif k == "waterslots":
            state["steps"].append(waterslots(v))
        elif k == "transdraw":
            state["steps"].append(transdraw(v))
        elif k == "terraindraw":
            state["steps"].append(terraindraw(v))
        elif k == "darkness":
            # A12 lane: a fixed darkness, as the display settings set it (no day/night cycle, level L every frame)
            gdb.execute("set var *(unsigned char *)&'env_t::night_shift' = 0")
            gdb.execute("set var *(signed char *)&'env_t::daynight_level' = %d" % int(v))
            state["steps"].append({"darkness": int(v)})
        elif k == "pw":   # T7: what the real window shows (tools/pw_capture.ps1 -> screen_<tag>.png). Raising a window needs its thread to answer, so the game keeps running frames until the capture ends
            import subprocess
            # the gate's zoomto calls win_change_zoom_factor() alone; the game's tool also marks the world dirty. Without it the window keeps the old picture while the framebuffer has the new one.
            gdb.execute("call (void)(*(void (*)(void))'simgraph32_mark_screen_dirty()')()", to_string=True)
            frames(2)
            p_ = subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.environ["GATE_PW"], "-ProcId", str(gdb.selected_inferior().pid), "-Out", os.path.join(OUT, "screen_%s.png" % v)],
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            for _i in range(400):
                if p_.poll() is not None:
                    break
                frames(4)
            so_ = p_.communicate(timeout=30)[0]
            state["steps"].append({"pw": v, "rc": p_.returncode, "out": so_.strip()[-160:]})
        elif k == "waterdraw":
            state["steps"].append(waterdraw(v))
        elif k == "pause":   # T7: the game's own karte_t::set_pause(true): the world (clock, light level, water stage) stands still between a dump and a screen capture; the display loop keeps running
            w_ = int(gdb.parse_and_eval("*(long long*)&'karte_t::world'"))
            gdb.execute("call (void)(*(void (*)(void*, char))'karte_t::set_pause(bool)')((void*)%d, 1)" % w_, to_string=True)
            state["steps"].append({"pause": v})
        elif k == "setnight":   # T7: simgraph32_set_daynight_level(L), for terraindraw with GATE_TDN=1
            fcall("night", int(v))
        elif k == "save":
            # A12 lane: save the running world with the game's own karte_t::save (as tools/saveworld.py), relative to
            # the work dir; an error if the call reports one or the file does not appear
            w_ = int(gdb.parse_and_eval("*(long long*)&'karte_t::world'"))
            ver_ = int(gdb.parse_and_eval("*(long long*)*(long long*)&'.refptr._ZN5env_t20savegame_version_strE'"))
            # testing-9 lane: karte_t::save redraws its progress bar through intr_refresh_display, the gate's own breakpoint;
            # without disabling it gdb abandons the call half way and the save file stays empty
            gdb.execute("disable breakpoints")
            try:
                r_ = gdb.parse_and_eval("(*(char* (*)(void*, char const*, char, char const*, char))'karte_t::save(char const*, bool, char const*, bool)')((void*)%d, \"%s\", 0, (char const*)%d, 1)" % (w_, v, ver_))
            finally:
                gdb.execute("enable breakpoints")
            msg_ = "" if int(r_) == 0 else r_.string()
            state["steps"].append({"save": v, "result": msg_})
            if msg_:
                state["errors"].append("save %s: %r" % (v, msg_))
        elif k == "dayforce":
            # the game's own day switch: env_t::night_shift = false and env_t::daynight_level = 0, as the display
            # settings set them; the next frames are then drawn at day (simview.cc sets the level every frame)
            gdb.execute("set var *(unsigned char *)&'env_t::night_shift' = 0")
            gdb.execute("set var *(signed char *)&'env_t::daynight_level' = 0")
            state["steps"].append({"dayforce": True})
        elif k == "fittest":
            state["steps"].append(fittest(v))
        elif k == "fitseq":
            state["steps"].append(fitseq([int(t) for t in v.split(",")]))
        elif k == "iconsize":
            # renderer-independent: env_t::iconsize only (usable on the 16-bit executables, whose image table differs)
            state["steps"].append({"tag": v, "iconsize": list(struct.unpack("<ii", mem(sym("env_t::iconsize"), 8)))})
        elif k == "drawall":
            state["steps"].append(drawall(v))
        elif k == "tccraw":
            state["steps"].append(tccraw(v))
        elif k == "dump16":
            # r12377 lane: the 16-bit renderer's framebuffer (simgraph16 textur, PIXVAL = 16 bit) -> fb16_TAG.raw
            # (header 'STLB' w h, then w*h uint16), compared for equality only
            w16, h16, p16 = u32("disp_actual_width"), u32("disp_height"), ptr("textur")
            pitch16 = u32("disp_width")
            rows16 = [mem(p16 + y * pitch16 * 2, w16 * 2) for y in range(h16)]
            with open(os.path.join(OUT, "fb16_%s.raw" % v), "wb") as f16:
                f16.write(struct.pack("<III", 0x424C5453, w16, h16))
                f16.write(b"".join(rows16))
            state["steps"].append({"tag": v, "fb16": [w16, h16]})
        elif k == "img16":
            # r12377 lane: the 16-bit renderer's image table (simgraph16 struct imd, x86-64, 176 bytes: w,h int16 at 4,6;
            # base_w, base_h int16 at 160,162) -> img16_TAG.csv, to compare fitted toolbar icons with the XR32 build
            n16, p16 = u32("anz_images"), ptr("images")
            raw16 = mem(p16, n16 * 176) if n16 else b""
            with open(os.path.join(OUT, "img16_%s.csv" % v), "w", newline="\n") as f16:
                f16.write("image,w,h,base_w,base_h\n")
                for i in range(n16):
                    w16, h16 = struct.unpack_from("<hh", raw16, i * 176 + 4)
                    bw16, bh16 = struct.unpack_from("<hh", raw16, i * 176 + 160)
                    f16.write("%d,%d,%d,%d,%d\n" % (i, w16, h16, bw16, bh16))
            state["steps"].append({"img16": v, "images": n16, "iconsize": list(struct.unpack("<ii", mem(sym("env_t::iconsize"), 8)))})
        elif k == "theme":
            # r12377 lane: switch the theme while the game runs, exactly as the theme selector does
            # (gui_theme_t::themes_init(path, true, true) -> iconsize recomputed -> tool_t::update_toolbars())
            res = gdb.parse_and_eval("(*(char (*)(char *, char, char))'%s')(\"%s\", 1, 1)" % (FN["theme"][1], v))
            state["steps"].append({"theme": v, "returned": int(res) & 0xFF})
        elif k == "nightids":
            # testing-9 lane (Wieslet): the images whose XR32 node carries a night plane (XNEX), read from the slot table:
            # slot img* (offset 8) -> stlab_xr32_image_t {uint16 w,h @0,2; uint8* night @40 on x86-64}. The node's w,h must equal
            # the image table's base size, or the layout is wrong and the step fails. Sets GATE_NIGHT_IDS for a following night step.
            ims_ = images()
            ids_ = []
            for i_, s_ in enumerate(slots()):
                if not s_[1]:
                    continue
                w_, h_ = struct.unpack("<HH", mem(s_[1], 4))
                np_ = struct.unpack("<Q", mem(s_[1] + 40, 8))[0]
                if np_:
                    if i_ >= len(ims_) or (ims_[i_][6], ims_[i_][7]) != (w_, h_):
                        raise RuntimeError("nightids: slot %d node %dx%d, image table %s" % (i_, w_, h_, ims_[i_][6:8] if i_ < len(ims_) else "-"))
                    ids_.append(i_)
            os.environ["GATE_NIGHT_IDS"] = ",".join(str(i_) for i_ in ids_)
            with open(os.path.join(OUT, "nightids_%s.txt" % v), "w") as f_:
                f_.write(",".join(str(i_) for i_ in ids_))
            state["steps"].append({"nightids": v, "images_with_night_plane": len(ids_), "xr32_slots": sum(1 for s_ in slots() if s_[1])})
        elif k == "nightraw":
            # testing-9 lane (Wieslet): for every GATE_NIGHT_IDS image, the node's day plane (rgba @16) and night plane (@40),
            # straight RGBA8888 w*h*4, and the area the engine draws (draw_alone, player 0, day/night ON) at each level ->
            # nightraw/<id>_day.rgba, <id>_night.rgba, <id>_L<lv>.argb (AREA x AREA ARGB words), nightraw/index.csv
            lv_ = [int(t) for t in v.split(",")]
            ids_ = [int(t) for t in os.environ.get("GATE_NIGHT_IDS", "").split(",") if t.strip().isdigit()]
            d_ = os.path.join(OUT, "nightraw"); os.makedirs(d_, exist_ok=True)
            sl_ = slots()
            with open(os.path.join(d_, "index.csv"), "w", newline="\n") as f_:
                f_.write("image,w,h,node_x,node_y,area,levels\n")
                for i_ in ids_:
                    ip_ = sl_[i_][1]
                    w_, h_, nx_, ny_ = struct.unpack("<HHhh", mem(ip_, 8))
                    dp_ = struct.unpack("<Q", mem(ip_ + 16, 8))[0]; np_ = struct.unpack("<Q", mem(ip_ + 40, 8))[0]
                    open(os.path.join(d_, "%d_day.rgba" % i_), "wb").write(mem(dp_, w_ * h_ * 4))
                    open(os.path.join(d_, "%d_night.rgba" % i_), "wb").write(mem(np_, w_ * h_ * 4))
                    f_.write("%d,%d,%d,%d,%d,%d,%s\n" % (i_, w_, h_, nx_, ny_, AREA, "/".join(str(x) for x in lv_)))
            for l_ in lv_:
                fcall("night", l_)
                for i_ in ids_:
                    r_, a_ = draw_alone(i_, None, 0, True)
                    open(os.path.join(d_, "%d_L%d.argb" % (i_, l_)), "wb").write(a_)
            fcall("night", 0)
            state["steps"].append({"nightraw": lv_, "images": len(ids_)})
        elif k == "night":
            state["steps"].append(night([int(t) for t in v.split(",")]))
        elif k == "imginfo":
            state["steps"].append(imginfo([int(t) for t in v.split(",")]))
        elif k == "tframe":
            state["steps"].append(tframe(v))
        elif k == "dirtyall":
            gdb.parse_and_eval("(*(void (*)(void))'simgraph32_mark_screen_dirty()')()")
            state["steps"].append({"dirtyall": v})
        elif k == "zoom":
            state["steps"].append({"sdl": v, "zoom_index": zoom_index()})   # backend-independent (also SDL2)
        elif k == "sdl":
            state["steps"].append(sdlinfo(v))
        elif k == "call":
            state["steps"].append(call_step(v))
        elif k == "untillog":
            # XR32-TESTING5: let the game run until script-scenario.log (in the working directory) contains TEXT,
            # 20 frames at a time, at most MAX frames; fails closed (error) if it never appears
            text, _, mx = v.partition("|")
            n, found = 0, False
            while n < int(mx or "6000") and not found:
                frames(20)
                n += 20
                try:
                    found = text in open("script-scenario.log", errors="replace").read()
                except OSError:
                    found = False
            state["steps"].append({"untillog": text, "frames": n, "found": found})
            if not found:
                raise RuntimeError("untillog: '%s' not in script-scenario.log after %d frames" % (text, n))
        elif k == "sh":
            state["steps"].append(sh_step(v.replace("%3B", ";")))
        elif k == "geo":
            state["steps"].append(geo(v))
        elif k == "drawbox":
            state["steps"].append(drawbox(v))
        elif k == "basedraw":
            state["steps"].append(basedraw(v))
        elif k == "uiday":
            state["steps"].append(uiday([int(t) for t in v.split(",")]))
        elif k == "objids":
            state["steps"].append(objids(v.split(",")))
        elif k == "objdraw":
            state["steps"].append(objdraw([int(t) for t in v.split(",")]))
        else:
            # A12 lane: an unknown step is an error, never silently skipped
            state["errors"].append("unknown step %r" % k)
except Exception as e:   # recorded, never hidden
    state["errors"].append(repr(e))
state["id0"] = ID0
state["id0_found"] = FOUND
state["slot_symbols"] = SLOT_SYMBOLS
with open(os.path.join(OUT, "state.json"), "w") as f:
    json.dump(state, f, indent=1)
gdb.execute("kill", to_string=True)
