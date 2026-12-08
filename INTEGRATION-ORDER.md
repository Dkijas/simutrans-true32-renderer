# A possible integration order

A proposal only: every step can be refused, reshaped or reordered.

**Rules for each step:**
- one purpose per step;
- builds at depth 0 and 16 (and 32 once a 32-bit renderer is in), SDL2 and SDL3;
- the automated suite passes;
- the 16-bit framebuffer is byte-identical on fixed scenes unless the step announces a visible change;
- each step can be reverted alone;
- no step changes the pak format.

## Stage 1: useful to Standard with no XR32 code (patches ready)

| Step | Patch | Why this position |
| --- | --- | --- |
| 1 | **U5** `ole32` | CMake + MinGW and CMake + MSVC cannot link r12423 without it. It goes first so that every later step builds unmodified |
| 2 | **U6** `STORED_PIXVAL` typing | a no-op: the executable is byte-identical |
| 3 | **U1** translucent decode | U2 relies on it for translucent mask words |
| 4 | **U2** mask specials | |
| 5 | **U3** no new specials in composed terrain | the one visible change on an official pak (40 night pixels of pak64.german); needs your answer on r12388's intent |
| 6 | **S1** colour boundaries through `gfx` | fixes the dedicated-server minimap colours. Identical bytes on default builds (Q3) |
| (7) | the outside-map repaint every frame | stale pixels stay outside the map after a zoom-out on 16-bit. **No patch yet**, Q9 |

**Applied in this order** on a fresh r12423 export, each of the six states was built from scratch (SDL3, 16-bit). The final state was also built for SDL2, depth 0 and makeobj, and passed the suite (`VALIDATION-SUMMARY.md` §2).

## Stage 2: preparing for two renderers (not written; needs Q1 and Q4)

| Step | Content | Notes |
| --- | --- | --- |
| 8 | one `FLAGGED_PIXVAL` layout wide enough for a 32-bit colour | about 20 lines in `simcolor.h` |
| 9 | shared blit and zoom cores used by `simgraph16` | taken from XR32; must stay byte-identical and not slower |
| 10 | `PIXVAL` = `uint32` for graphic builds; `simgraph16` keeps an internal 16-bit type | 6 type errors measured, 175 mentions to review |
| 11 | backends take the surface format from the renderer at `init` | SDL2, SDL3, GDI |
| 12 | `simgraph_select()` can return any compiled renderer; **one switch after the pak's `simuconf.tab`**; rename `set_zoom_factor` | the point #109 asks for; it also serves a later "hardware if available" choice |

## Stage 3: XR32 as an optional renderer (off by default)

| Step | Content |
| --- | --- |
| 13 | `simgraph32` drawing traditional images only |
| 14 | **format decision, no code:** the XR32/XNEX node layout and version, one transparency rule, tag names (Q7) |
| 15 | the XR32 image reader; derived ground tiles through `gfx` hooks (X1); the `simuconf.tab` key (X2) |
| 16 | the makeobj XR32 writer as an option |
| 17 | DAY/NIGHT pictures as an experimental setting |
| 18 | the `renderer` key (`classic` / `truecolour` / later `auto`, `hardware`) |

Stages 2 and 3 are listed so that the direction is visible. **Only stage 1 is proposed now.**
