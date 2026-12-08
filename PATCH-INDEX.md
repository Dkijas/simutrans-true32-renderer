# Patch index

**Base:** r12423 for the six Standard patches; the XR32 tree for X1 and X2.

**Line counts:** taken from the diff, blank lines included.

**State values:**
- **ready for review:** nothing open on my side;
- **with limitations:** ready, but some checks were not possible here;
- **depends on your decision:** the code is ready, and whether it is wanted is your call.

| ID | Purpose | Files | +/− | Needs | Visible change | State |
| --- | --- | --- | --- | --- | --- | --- |
| **U5** | `old32` → `ole32` in `CMakeLists.txt` (typo from r12362). CMake cannot link on MinGW or MSVC without it | 1 | +1 −1 | — | none | ready for review |
| **U6** | pak words in `ground_desc.cc` and `image_reader.cc` typed `STORED_PIXVAL`, not screen `PIXVAL` | 2 | +9 −9 | — | none: the executable is **byte-identical** | ready for review |
| **U1** | `image_t::get_rgba()` decodes red and green of translucent words; they came back as 0 | 1 | +2 −2 | — | only terrain built from translucent texture or mask words. No public pak was found with any | ready for review |
| **U2** | `create_alpha_tile()` uses a special or translucent mask word as its RGB colour (r12388 decoded it and then dropped it) | 1 | +7 −8 | U1 for translucent words (none found in paks) | 1 blue level of the transition mask on pak64.german and pak48.Excentrique; more on paks with greys equal to special keys | ready for review |
| **U3** | `create_textured_tile()` writes the mixed colour as plain RGB555, never as a special colour | 1 | +3 −1 | — | **40 pixels of pak64.german** (snow and arctic slopes) darken at night again, as before r12388. Byte-identical to r12387 there | depends on your decision: r12388's intent for special colours in composed terrain |
| **S1** | colour boundaries through `gfx`: `rgb_to_pixval`, fixed RGB565 on the wire and in saves, `special_pal` shared so that `simgraph0` has real colours, `tabfile` through `gfx`, makeobj `sizeof(STORED_PIXVAL)` | 9 (1 new header) | +107 −45 | — | **dedicated servers' minimap previews in the right colours** (fixes a bug); nothing else | with limitations: Windows only, checked at unit and process level, no end-to-end network game. Q3 |
| **X1** | XR32 tree: derived ground tiles through two optional `gfx` hooks; no `COLOUR_DEPTH` test in `ground_desc.cc` | 5 | +20 −19 | a 32-bit renderer in the tree | none: 0 of 5,850 tile rows change | depends on your decision (Q2); not for Standard now |
| **X2** | XR32 tree: `xr32_images` key in `simuconf.tab`; the environment variable stays as a diagnostic override | 4 | +10 −2 | a 32-bit renderer in the tree | none by default (off) | depends on your decision (Q5 names); not for Standard now |

## Dependencies, stated in full

- **How they apply:**
  - every Standard patch applies alone on r12423 with 0 fuzz and 0 offset;
  - U2, U3 and U6 touch the same file (`ground_desc.cc`) but never the same lines, and they apply in any order.
- **How they work together:**
  - **U2 needs U1** to decode translucent mask words correctly. No public pak has such a word, so U2 alone is still correct for every pak checked.
  - **S1 needs nothing.** U6 and S1 together make every pak-word type in the engine and in makeobj `STORED_PIXVAL`.
  - **X1 and X2** need the 32-bit renderer (`simgraph32`). They do not apply to Standard.
- **Not delivered here:** the outside-map repaint (one hunk of the XR32 `simview.cc`, Q9). It is described in `INTEGRATION-ORDER.md`, with no patch yet.

## Rollback

Each patch is meant to be its own revision.
- **Builds:** no patch needs another one to compile. Each U patch alone, and every prefix of the order in `INTEGRATION-ORDER.md`, was built.
- **Savegames:** S1 changes no file format version. On RGB565 builds (SDL2, SDL3, default GDI) its saved colour words are the same bytes r12423 writes, so saves move freely in both directions.
