"""rename_stlab.py <tree> <list of files XR32 changes> [--dry] - naming cleanup of the XR32 candidate (prissi, forum #117:
"filenames starting with "stlab_" are nondescriptive and are better renamed to something that has a meaning to a human").
NAMES ONLY: no statement, constant, branch or format changes; the only code change is that four makeobj environment variables
get a descriptive name and keep reading the old one as a deprecated alias. tests/ is never touched (tests/ai/stlab_probe is upstream).
Order: 1. file renames (git mv by the caller from the printed list) and path strings, 2. protected old env-var literals,
3. mission tags in comments, 4. special identifier map, 5. prefix rules, 6. collision check against every identifier that already
exists in the tree (any collision: nothing is written). Prints a summary; writes logs of every mapping applied."""
import os, re, sys, collections

tree, listfile = sys.argv[1], sys.argv[2]
dry = "--dry" in sys.argv
files = [l.strip() for l in open(listfile) if l.strip() and not l.startswith("tests/")]

FILES = {  # old path -> new path
    "src/simutrans/display/stlab_xr32.cc": "src/simutrans/display/xr32_image.cc",
    "src/simutrans/display/stlab_xr32.h": "src/simutrans/display/xr32_image.h",
    "src/simutrans/display/stlab_xr32_hook.cci": "src/simutrans/display/xr32_image_renderer.cci",
    "src/simutrans/display/stlab_xr32_load.cci": "src/simutrans/display/xr32_image_loader.cci",
    "src/simutrans/display/stlab_xr32_zoom.cci": "src/simutrans/display/xr32_image_zoom.cci",
    "src/simutrans/display/stlab_xr32_linear.h": "src/simutrans/display/srgb_linear.h",
    "src/simutrans/descriptor/writer/stlab_xr32_writer.cc": "src/simutrans/descriptor/writer/xr32_writer.cc",
    "src/simutrans/descriptor/writer/stlab_xr32_writer.h": "src/simutrans/descriptor/writer/xr32_writer.h",
    "src/simutrans/descriptor/writer/stlab_semantic.cc": "src/simutrans/descriptor/writer/xr32_semantic.cc",
    "src/simutrans/descriptor/writer/stlab_semantic.h": "src/simutrans/descriptor/writer/xr32_semantic.h",
    "src/simutrans/descriptor/writer/stlab_semantic_masks.cc": "src/simutrans/descriptor/writer/xr32_semantic_masks.cc",
    "src/simutrans/descriptor/writer/stlab_semantic_masks.h": "src/simutrans/descriptor/writer/xr32_semantic_masks.h",
    "src/simutrans/descriptor/writer/stlab_mres_writer.cc": "src/simutrans/descriptor/writer/mres_writer.cc",
    "src/simutrans/descriptor/writer/stlab_mres_writer.h": "src/simutrans/descriptor/writer/mres_writer.h",
}
# path strings as they appear in #include, CMake, Makefile, vcxitems (basename replacements, longest first)
PATHS = sorted(((os.path.basename(a), os.path.basename(b)) for a, b in FILES.items()), key=lambda x: -len(x[0]))

ENV = {  # old literal -> new literal; the old one stays readable
    "STLAB_XR32_WRITE": "MAKEOBJ_XR32_WRITE",
    "STLAB_XR32_DEFLATE": "MAKEOBJ_XR32_DEFLATE",
    "STLAB_SEM_REPORT": "MAKEOBJ_XR32_SEMANTIC_REPORT",
    "STLAB_NIGHT_UNMIX": "MAKEOBJ_XR32_NIGHT_UNMIX",
}
TAGS = {  # mission tags in comments -> what the code is
    "STLAB-RGBA32-END-TO-END-MAKEOBJ-RUNTIME-01": "XR32 makeobj writer",
    "STLAB-RGBA32-SEMANTIC-ALPHA-PROBE-01": "the semantic alpha probe",
    "STLAB-RGBA32-NODE-DESIGN-01": "the XR32 node design",
    "XR32-PRISSI-NIGHT-IMAGE-PROTOTYPE-01": "XR32 night images (experiment)",
    "XR32-SEMANTIC-MASK-PIPELINE-01": "XR32 semantic masks",
    "XR32-UI-DAYTIME-01": "XR32 daytime interface images",
    "XR32-UI-BASE-01": "XR32 1:1 interface runs",
    "XR32-IMAGE-IDENTITY-01": "XR32 image identity",
    "XR32-COAST-RENDERING-01": "XR32 coast rendering",
    "XR32-FIT-IMG-TO-WIDTH-01": "XR32 fit to width",
    "XR32-A12-TERRAIN-01": "XR32 derived terrain",
    "XR32-ZOOM-GEOMETRY-01": "XR32 zoom geometry",
    "XR32-NONZOOMABLE-01": "XR32 non-zoomable images",
    "XR32-A4-PHASE-CACHE-OPTIMIZATION-01": "XR32 coast phase cache",
}
SPECIAL = {  # generic code keeps no XR32 prefix; include guards follow the new file names
    "stlab_xr32": "xr32",                              # the loader's log tag (the prefix rule would give xr32_xr32)
    "stlab_lin16": "srgb_to_linear16",
    "stlab_lin_thr": "linear_to_srgb_thresholds",
    "stlab_lin_encode": "linear_to_srgb",
    "stlab_mres_main": "mres_main",
    "stlab_mres_writer": "mres_writer",
    "stlab_xr32_linear": "srgb_linear",
    "stlab_xr32_hook": "xr32_image_renderer",
    "stlab_xr32_load": "xr32_image_loader",
    "stlab_base_runs": "xr32_base_run_cache",          # the cache; stlab_xr32_base_runs is the function reading it
    "STLAB_CLASS_PLAYER_1": "XR32_SEMANTIC_CLASS_PLAYER_1",  # writer macros; XR32_CLASS_* are the loader's own constants
    "STLAB_CLASS_PLAYER_2": "XR32_SEMANTIC_CLASS_PLAYER_2",
    "STLAB_CLASS_LIGHT": "XR32_SEMANTIC_CLASS_LIGHT",
    "DISPLAY_STLAB_XR32_LINEAR_H": "DISPLAY_SRGB_LINEAR_H",
    "DISPLAY_STLAB_XR32_H": "DISPLAY_XR32_IMAGE_H",
    "DESCRIPTOR_WRITER_STLAB_XR32_WRITER_H": "DESCRIPTOR_WRITER_XR32_WRITER_H",
    "DESCRIPTOR_WRITER_STLAB_SEMANTIC_MASKS_H": "DESCRIPTOR_WRITER_XR32_SEMANTIC_MASKS_H",
    "DESCRIPTOR_WRITER_STLAB_SEMANTIC_H": "DESCRIPTOR_WRITER_XR32_SEMANTIC_H",
    "DESCRIPTOR_WRITER_STLAB_MRES_WRITER_H": "DESCRIPTOR_WRITER_MRES_WRITER_H",
}
PHRASES = [  # lab labels in comments, after TAGS; a review branch is neither "laboratory only" nor integrated
    ("STLAB probe, NOT FOR COMMIT", "XR32 makeobj writer"),
    ("STLAB probe: ", "XR32: "),
    ("NOT FOR COMMIT. Laboratory only.", "Under review; not part of the trunk."),
    (" -- NOT FOR COMMIT.", "."),
    (" -- NOT FOR COMMIT:", ":"),
    (" -- NOT FOR COMMIT */", " */"),
    (". NOT FOR COMMIT.", "."),
]
IDENT = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*\b")


def new_ident(w):
    if w in SPECIAL:
        return SPECIAL[w]
    for a, b in (("STLAB_XR32_", "XR32_"), ("stlab_xr32_", "xr32_"), ("STLAB_", "XR32_"), ("stlab_", "xr32_")):
        if w.startswith(a):
            return b + w[len(a):]
    if w == "stlab_xr32":
        return "xr32"
    if w == "STLAB":
        return "XR32"
    return w


def read(p):
    return open(os.path.join(tree, p), newline="", encoding="latin-1").read()


# identifiers that exist in the whole tree today (for the collision check)
existing = set()
existing_code = set()  # the same with comments and string literals removed
STRIP = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\\n])*"', re.S)
for root, dirs, fs in os.walk(os.path.join(tree, "src")):
    for f in fs:
        if f.endswith((".cc", ".h", ".cci", ".cpp", ".c", ".mm")):
            s = open(os.path.join(root, f), encoding="latin-1").read()
            existing.update(IDENT.findall(s))
            existing_code.update(IDENT.findall(STRIP.sub(" ", s)))

mapping = collections.Counter()
out = {}
for p in files:
    src_path = p
    s = read(src_path)
    t = s
    for a, b in PATHS:
        t = t.replace(a, b)
    for i, old in enumerate(ENV):  # the old names stay, as words, in code, messages and comments alike
        t = re.sub(r"\b%s\b" % old, "@@ENV%d@@" % i, t)
    for a, b in TAGS.items():
        t = t.replace(a, b)
    for a, b in PHRASES:
        t = t.replace(a, b)
    def sub(m):
        w = m.group(0)
        n = new_ident(w)
        if n != w:
            mapping[(w, n)] += 1
        return n
    t = IDENT.sub(sub, t)
    for i, old in enumerate(ENV):
        t = t.replace("@@ENV%d@@" % i, old)
    out[p] = t

# collisions: a new name that already names something else in the tree
news = {n for (o, n) in mapping}
olds = {o for (o, n) in mapping}
coll = sorted(n for n in news if n in existing_code and n not in olds)  # symbols; a log tag equal to some string is no collision
# two different old names mapped to one new name
inv = collections.defaultdict(set)
for (o, n) in mapping:
    inv[n].add(o)
merged = sorted((n, sorted(v)) for n, v in inv.items() if len(v) > 1)
print("files %d, identifier mappings %d (occurrences %d)" % (len(out), len(mapping), sum(mapping.values())))
print("collisions with existing identifiers: %s" % (coll or "none"))
print("several old names onto one new name: %s" % (merged or "none"))
left = sorted({w for t in out.values() for w in re.findall(r"\b\w*(?:stlab|STLAB)\w*\b", t)})
print("stlab/STLAB words left: %s" % left)
print("NOT FOR COMMIT left: %d" % sum(t.count("NOT FOR COMMIT") for t in out.values()))
if coll or merged:
    sys.exit("NOT WRITTEN")
if not dry:
    for p, t in out.items():
        open(os.path.join(tree, p), "w", newline="", encoding="latin-1").write(t)
    with open(os.path.join(os.path.dirname(listfile), "rename-map.txt"), "w") as f:
        for (o, n), c in sorted(mapping.items()):
            f.write("%s -> %s (%d)\n" % (o, n, c))
    print("written")
