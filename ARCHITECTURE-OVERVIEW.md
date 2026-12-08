# Architecture overview

All line references are to r12423.

## 1. What exists today

- **The renderer interface:**
  - `display/simgraph.h` defines `struct simgraph_t` (80 function pointers), and everything outside `display/` draws through `const simgraph_t *gfx`.
  - `simgraph_select()` returns `g_simgraph16` or `g_simgraph0`, chosen by `#if COLOUR_DEPTH`, so each executable has exactly one renderer.
- **Colour types (`simcolor.h`):**
  - `PIXVAL` is a screen colour: 16-bit, or 32-bit in the XR32 build;
  - `FLAGGED_PIXVAL` is a colour plus player, outline and transparency flags, which sit above bit 16;
  - `STORED_PIXVAL` is a pak word, and its 16-bit width is asserted;
  - `SAVED_PIXVAL` is 32-bit in savegames;
  - `NETWORK_PIXVAL` is 16-bit on the wire.
- **The start-up order (`simmain.cc`):**
  1. `gfx` select and init (928–941);
  2. system colours (945);
  3. skins (975–1000);
  4. **the pak selector** (1024);
  5. the pak's `simuconf.tab` (1072), then the user's again (1098), the addon's (1121), and the user's again;
  6. fonts and skins reloaded;
  7. `load_pakset()` (1220).

## 2. Where `PIXVAL` size matters (the audit)

505 mentions in 128 files were classified one by one.

| Class | Count / sites | Meaning |
| --- | --- | --- |
| SAFE | 341 declarations (GUI 201, other 140) | colour handles obtained from `gfx` and given back to `gfx`; no arithmetic on them |
| Boundary leaks | **3** | the screen format leaves the process or skips `gfx` |
| Renderer-colour caches (B1–B5) | 5 | minimap, city map, new-world previews, server-list minimap, small player-colour arrays. All are filled only from `gfx->palette_lookup()` and drawn with `gfx`, so they need a rebuild if the renderer changes, nothing more |
| Flag layout (R1) | `simcolor.h:17-60` | flags above a 16-bit colour; a wider colour needs a wider layout |
| Backends (K1–K4) | SDL2, SDL3, GDI, `simsys.h` | the surface format (RGB565 / GDI DIB) is fixed at compile time |
| Pak-word typing (S2–S4) | `ground_desc.cc` (7 lines), `image_reader.cc` (2), makeobj `image_writer.cc` (2) | pak words typed as screen `PIXVAL`. Harmless at 16 bits, wrong if `PIXVAL` widens |

**The three boundary leaks:**

| # | Site | What leaks | Effect today |
| --- | --- | --- | --- |
| C1 | `gameinfo_t::rdwr` | the server-list minimap is sent as the **sender's** screen word | **A dedicated server (depth 0, `simgraph0`) sends palette indices**, because `simgraph0::palette_lookup(i)` returns `i`. Clients draw them as RGB565, mostly as dark blue. A GDI build with `RGB555` and an SDL client also disagree |
| C2 | `message_t::node::rdwr` | non-player message colours are saved as screen words | a save moved between 555 and 565 builds changes those colours |
| C3 | `tabfileobj_t::get_color` | calls the backend's `get_system_color()` directly | correct while backend and renderer match one-to-one |

## 3. What S1 changes

1. **`gfx->rgb_to_pixval(rgb888_t)`**, the inverse of `get_pixval_rgb()`, added to `simgraph_t`:
   - `simgraph16` answers through `get_system_color()`;
   - `simgraph0` answers with the nearest palette index, because a depth-0 `PIXVAL` *is* a palette index.
2. **`special_pal`** moves from `simgraph16.cc` to `display/simgraph_palette.h`. This lets `simgraph0` answer `get_color_rgb()` and `get_pixval_rgb()` with real colours instead of black.
3. **The wire and savegame words become a fixed RGB565**, built with `gfx->get_pixval_rgb()` and read back with `gfx->rgb_to_pixval()`.
   - On SDL2, SDL3 and GDI-565 builds the bytes are identical to r12423 for all 65,536 words.
   - The only builds that change are GDI-555 and depth 0, the two that were wrong.
4. **`tabfile`** goes through `gfx`.
5. **makeobj** writes `image.len * sizeof(STORED_PIXVAL)`.

**Size:** +107 −45 in 9 files. No new savegame version and no protocol change.

## 4. Ground blending (#107, #114)

- **Since r12388, Standard's ground mix is already renderer-independent.**
  - `ground_desc.cc` reads pak words, mixes in RGB and writes pak words.
  - Every renderer converts those words at `register_image()`, as it does for any pak image.
  - So the "rgb into pixval" step already sits inside the renderer.
- **What is renderer-specific is only XR32's extra work:** a 32-bit picture of the same derived tiles, for water and climate transitions.
  - In the XR32 tree these calls were under `#if COLOUR_DEPTH == 32` inside `ground_desc.cc`.
  - X1 moves them behind two optional `gfx` hooks, `derive_water_tile` and `derive_climate_tile`, which are NULL in `simgraph16` and `simgraph0`. `ground_desc.cc` then has no `COLOUR_DEPTH` test.
  - X1 changes 0 of 5,850 derived-tile rows (`VALIDATION-SUMMARY.md` §5).

## 5. The minimap (#107)

- **Inside the game**, the minimap already takes every colour from `gfx->palette_lookup()` and draws with `gfx`. There is no 555/565 arithmetic in `minimap.cc`.
- **The only renderer-format boundary is the server-list copy sent over the network (C1)**, which S1 fixes.
- If renderers can change, the minimap and the other caches (B1–B5) are rebuilt after the switch. They already rebuild when their inputs change.

## 6. Renderer per pakset (#109)

| Level | What | State |
| --- | --- | --- |
| L1 | one renderer per executable; a `simuconf.tab` key chooses which **image data** is used | prototyped in the XR32 tree (X2) |
| L2 | several renderers compiled in; **one switch** after the pak's `simuconf.tab` and before `load_pakset()` | designed, not written. At that point only skins and fonts are registered, and no pak image exists yet |
| L3 | switching during a running game | not proposed (makie #108: not needed) |

**Measured obstacles to L2:**
- `simgraph16.cc` compiled with a 32-bit `PIXVAL` gives 6 errors, all stored-image pointers typed `PIXVAL*`.
- `simgraph16.o` and `simgraph32.o` linked together clash on exactly one global symbol, `set_zoom_factor(int)`.
- The backends fix the surface format at compile time (K1–K4).
- The flag layout (R1) needs widening.

## 7. OpenGL (#109)

Nothing here implements OpenGL. **What helps a future GPU renderer:**
- colours stay opaque handles;
- conversions go through `gfx`;
- the switch point after the pak's `simuconf.tab` is the same place where "hardware if available, else software" can be decided.

**What a GPU renderer would still need, and is out of scope here:** image upload at `register_image()`, a batching draw path, and dirty-region handling.
