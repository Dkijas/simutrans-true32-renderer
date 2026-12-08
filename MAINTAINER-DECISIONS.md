# Decisions that are yours

None of these is taken as decided. Each one ends with a concrete question.

**Two groups:**
- **Needed now:** the first patches (stage 1) need an answer.
- **Can wait:** they only matter once two renderers are compiled together, or once XR32 itself is proposed. Leaving them open delays nothing in stage 1.

Questions that a test could settle, or that are cheap to change later, were kept out of this list. Examples are the internal name of a hook, or whether a cache rebuilds lazily or eagerly.

## A. Needed for the first patches

### Q3 — The colour word on the wire and in savegames (S1)

**Problem.** Two places store screen colours: the server-list minimap on the network, and non-player message colours in savegames. Their meaning then depends on the build. A depth-0 dedicated server sends palette indices, and a GDI-555 build sends RGB555.

| Option | For | Against |
| --- | --- | --- |
| **(a) a fixed RGB565 word, through `gfx`** (S1) | no protocol or savegame version; identical bytes on SDL2, SDL3 and default GDI (65,536 of 65,536 words); fixes depth 0 and GDI-555 | 565 precision only, which is already the case today |
| (b) RGB888 with a new protocol and savegame version | full colour for a 32-bit renderer | version bump, compatibility code, no visible gain for a 64×64 preview |

- **Evidence:**
  - a server under gdb returns 256 of 256 palette indices unchanged;
  - with S1, 224 of 224 colours arrive right, against 0 of 224 before;
  - the bytes are identical on SDL3, using SDL's own `SDL_MapRGB`.
- **Recommendation: (a).**
- **Impact on Standard:** fixes the dedicated-server previews.
- **Impact on XR32 and OpenGL:** neither needs more than 565 for these two uses.
- **If deferred:** the dedicated-server bug stays.

**Question:** *Is a fixed RGB565 word, built through `gfx`, acceptable for the server-list minimap and for saved message colours?*

### P1 — The intent of r12388 for special colours in composed terrain (U3)

**Problem.**
- **Behaviour since r12388:** `create_textured_tile()` re-encodes each mixed colour with `get_pixval()`. That turns any exact match of a special colour into the special itself.
- **Effect on pak64.german:** 40 pixels on snow and arctic slopes become non-darkening greys, which stay bright at night.
- **Before r12388:** a mixed pixel was never special.

| Option | For | Against |
| --- | --- | --- |
| **(a) never special** (U3; the pre-r12388 rule) | restores the old picture exactly (byte-identical to r12387 on those frames) | a texture cannot carry lights through the mix |
| (b) keep r12388 | none known | a key survives only under an exactly neutral light pixel, so the result is scattered dots |
| (c) pass an opaque special texture word through unmixed | lets terrain textures carry lights on purpose | a new, explicit design |

- **Recommendation: (a)** now; (c) later if lights in terrain are wanted.
- **Impact on XR32:** none, since it reads the same words.
- **Impact on OpenGL:** none.
- **If deferred:** the 40 bright pixels stay.

**Question:** *Were special colours in composed terrain intended by r12388, or is the old "never special" rule right?*

## B. Can wait (stage 2 and later)

### Q1 — What is `PIXVAL` when renderers coexist?

**Context.** `simgraph16.cc` compiled with a 32-bit `PIXVAL` gives 6 errors, all of them stored-image `PIXVAL*` pointers. One global symbol clashes between `simgraph16.o` and `simgraph32.o`.

| Option | For | Against |
| --- | --- | --- |
| **(a) `PIXVAL` = `uint32` in every graphic build; each renderer keeps its own internal pixel type** | smallest change; colours stay opaque handles; fits a GPU renderer | `simgraph16` must narrow at its entry points; needs a performance check |
| (b) keep it per build | no work | no two renderers in one executable |
| (c) RGB888 everywhere outside the renderers | conceptually clean | touches every colour site (341 declarations), and the conversion cost moves to every draw call |

- **Recommendation: (a).**
- **Impact:**
  - on XR32, it is the precondition for L2;
  - on Standard, none if the 16-bit framebuffer stays byte-identical, which is required;
  - on OpenGL, the same handle model.
- **If deferred:** stage 1 is unaffected.

**Question:** *Is one 32-bit `PIXVAL` with renderer-internal pixel types the direction you want?*

### Q4 — How is the renderer chosen per pakset?

**Context.** The renderer exists before the pak selector (#109). After the pak's `simuconf.tab` and before `load_pakset()`, only skins and fonts are registered.

| Option | For | Against |
| --- | --- | --- |
| **(a) switch once at that point** (`exit`, select, `init`, reload skins and fonts) | no pak image to re-register; the same point can choose "hardware, else software" | the window closes and reopens once, unless a backend keeps the window |
| (b) restart the program with the chosen renderer | trivial | poor experience |
| (c) no per-pak choice (the user picks the renderer) | simplest | does not answer makie's request at L2 |

- **Recommendation: (a).**
- **If deferred:** L1 (X2) still works in an XR32 build.

**Question:** *Do you agree with a single switch between the pak's `simuconf.tab` and `load_pakset()`?*

### Q2 — Where does ground blending live?

| Option | For | Against |
| --- | --- | --- |
| **(a) keep the pak-word mix in `ground_desc.cc`; renderers may add their own picture through optional `gfx` hooks** (X1) | one copy of the mix; Standard unchanged; the mix is already renderer-independent since r12388 (#114) | two hook entries in `simgraph_t` |
| (b) move the whole mix into each renderer | each renderer fully owns its terrain | duplicated logic, one copy per renderer |

- **Evidence:** X1 changes 0 of 5,850 derived-tile rows.
- **Recommendation: (a).**
- **If deferred:** it only affects the XR32 tree.

**Question:** *Are optional `gfx` hooks for a renderer's own derived terrain acceptable, with the shared mix staying where it is?*

### Q5 — Configuration names

- **Proposal:**
  - `xr32_images = 0/1` now;
  - later `renderer = classic / truecolour / auto / hardware`;
  - the existing `simuconf.tab` order (user > addon > pak > global);
  - environment variables kept as diagnostic overrides only.
- **Reversible**, since these are names only.
- **If deferred:** X2 keeps its working name.

**Question:** *Which names do you want for these keys?*

### Q6 — `auto` by pak content, or declared by the author?

- **Evidence:** detection would need a scan of every pak file before the renderer exists. In the current PAK128.German beta, 798 of 799 paks carry XR32 nodes, so "has XR32 data" does not tell what the author wants.
- **Recommendation:** declared in the pak's `simuconf.tab`.

**Question:** *Is an explicit declaration by the pakset acceptable instead of detection?*

### Q7 — The XR32 node format

**Context.** The lab format works, but it carries two transparency rules: the day plane uses the key colour `E7FFFF`, and the night plane uses alpha 0. Its tag names are also lab names.

**Recommendation:** revise it once, with a version field, **before** any reader or writer is proposed. Already-published beta paks would then need a rebuild with the new makeobj, or a reader that keeps accepting the lab layout.

**Question:** *Should the node format be revised before it is proposed, and do you want a compatibility reader for the beta paks?*

### Q8 — The water rule of r12388

**Context.** In the binary (water) branch, r12388 copies the texture even where the light map is black, while r12387 kept black there. The function comment still describes the old rule.

**Evidence:** 0 light-map words equal to 0 inside water runs in 13 paks, so no pixel changes today.

**Question:** *Is the new rule intended, so that only the comment needs updating?*

### Q9 — Repaint outside the map every frame

- **Evidence:** after a zoom-out, stale pixels stay outside the map on the 16-bit renderer. XR32 repaints there every frame.
- **Cost:** a few lines in `simview.cc`.
- **Recommendation:** yes.

**Question:** *Repaint outside the map on every frame, or only when `background_dirty` is set?*
